"""Informations complémentaires : nom de route, caméra proche, liens cartes."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import requests
import yaml

from .geo import haversine_km

_logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"


@dataclass
class Camera:
    name: str
    lat: float
    lon: float
    url: str
    image_url: str | None = None
    image_allowed: bool = False


def load_cameras(path: str | Path) -> list[Camera]:
    path = Path(path)
    if not path.exists():
        return []
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return [Camera(**c) for c in raw.get("cameras") or []]
    except (yaml.YAMLError, TypeError) as exc:
        _logger.error("cameras.yaml invalide (%s) : caméras ignorées", exc)
        return []


def nearest_camera(lat: float, lon: float, cameras: list[Camera], max_km: float) -> tuple[Camera, float] | None:
    best = None
    for cam in cameras:
        d = haversine_km(lat, lon, cam.lat, cam.lon)
        if d <= max_km and (best is None or d < best[1]):
            best = (cam, d)
    return best


def road_name(lat: float, lon: float, user_agent: str, timeout: int = 10) -> str | None:
    """Nom/numéro de la route via OpenStreetMap Nominatim ; None si indisponible."""
    try:
        resp = requests.get(
            NOMINATIM_URL,
            params={"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "format": "jsonv2", "zoom": 16,
                    "namedetails": 1, "accept-language": "fr"},
            headers={"User-Agent": user_agent},
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        _logger.warning("géocodage Nominatim indisponible : %s", exc)
        return None
    names = data.get("namedetails") or {}
    ref = names.get("ref")
    name = names.get("name") or (data.get("address") or {}).get("road")
    if ref and name and ref not in name:
        return f"{ref.replace(';', ' / ')} – {name}"
    return (ref.replace(";", " / ") if ref else None) or name


def map_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"


def navigation_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.6f},{lon:.6f}&travelmode=driving"


def waze_url(lat: float, lon: float) -> str:
    return f"https://waze.com/ul?ll={lat:.6f},{lon:.6f}&navigate=yes"
