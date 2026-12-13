"""Filtrage des incidents par type et par zone."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .datex import Incident
from .geo import haversine_km


@dataclass(frozen=True)
class Zone:
    name: str
    lat: float
    lon: float
    radius_km: float
    label: str | None = None  # nom affiché dans les notifications (ex. en arabe)

    @property
    def display_name(self) -> str:
        return self.label or self.name


def matches_type(incident: Incident, incident_types: dict[str, list[str] | None]) -> bool:
    if incident.record_type not in incident_types:
        return False
    allowed = incident_types[incident.record_type]
    if not allowed:
        return True
    return any(s in allowed for s in incident.subtypes)


def is_active(incident: Incident, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    if incident.validity_status and incident.validity_status not in ("active", "definedByValidityTimeSpec"):
        return False
    if incident.start_time and incident.start_time > now:
        return False
    if incident.end_time and incident.end_time < now:
        return False
    return True


def nearest_zone(incident: Incident, zones: list[Zone]) -> tuple[Zone, float] | None:
    """Zone la plus proche contenant l'incident, avec la distance au centre en km."""
    if incident.lat is None or incident.lon is None:
        return None
    best = None
    for zone in zones:
        d = haversine_km(incident.lat, incident.lon, zone.lat, zone.lon)
        if d <= zone.radius_km and (best is None or d < best[1]):
            best = (zone, d)
    return best


def nearest_depot(lat: float, lon: float, depots: list[dict]) -> tuple[str, float] | None:
    """(nom affiché, distance en km) du dépôt le plus proche, ou None s'il n'y en a pas."""
    return min(
        ((d.get("label") or d["name"], haversine_km(lat, lon, d["lat"], d["lon"])) for d in depots),
        key=lambda x: x[1],
        default=None,
    )
