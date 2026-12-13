"""Lecture des flux DATEX II (v2 et v3), indépendante des préfixes de namespace."""
from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime

from .geo import bearing_deg, lambert72_to_wgs84
from .i18n import KNOWN_LANES

_logger = logging.getLogger(__name__)

XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"

@dataclass
class Incident:
    source: str
    record_id: str
    situation_id: str
    record_type: str
    subtypes: list[str] = field(default_factory=list)
    lat: float | None = None
    lon: float | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    validity_status: str | None = None
    # Codes traduits à l'affichage : "bound:northBound", "bearing:0..7", "alertc:negative"
    direction: str | None = None
    lanes: list[str] = field(default_factory=list)  # codes DATEX II (hardShoulder, rightLane…)
    lanes_restricted: int | None = None
    comment: str | None = None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_all(elem: ET.Element, name: str):
    return (e for e in elem.iter() if _local(e.tag) == name)


def _find_text(elem: ET.Element, name: str) -> str | None:
    for e in _find_all(elem, name):
        if e.text and e.text.strip():
            return e.text.strip()
    return None


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _to_wgs84(lat: float, lon: float) -> tuple[float, float]:
    # Le Verkeerscentrum place des mètres Lambert 72 dans <latitude>/<longitude>
    # (latitude = Y/nord, longitude = X/est).
    if abs(lat) > 90 or abs(lon) > 180:
        return lambert72_to_wgs84(lon, lat)
    return lat, lon


def _position(record: ET.Element) -> tuple[float | None, float | None, str | None]:
    """Retourne (lat, lon, direction déduite de la géométrie)."""
    for name in ("pointCoordinates", "locationForDisplay"):
        for e in _find_all(record, name):
            la, lo = _find_text(e, "latitude"), _find_text(e, "longitude")
            if la and lo:
                lat, lon = _to_wgs84(float(la), float(lo))
                return lat, lon, None
    for pos_list in _find_all(record, "posList"):
        if not pos_list.text:
            continue
        values = [float(v) for v in pos_list.text.split()]
        pairs = list(zip(values[0::2], values[1::2]))
        if not pairs:
            continue
        srs = ""
        for e in record.iter():
            if pos_list in list(e):
                srs = e.get("srsName", "")
                break
        if "31370" in srs or abs(pairs[0][0]) > 180:
            points = [lambert72_to_wgs84(x, y) for x, y in pairs]
        else:
            points = pairs  # EPSG:4326 en GML : ordre lat lon
        mid = points[len(points) // 2]
        direction = None
        if len(points) >= 2 and points[0] != points[-1]:
            direction = f"bearing:{int((bearing_deg(*points[0], *points[-1]) + 22.5) // 45) % 8}"
        return mid[0], mid[1], direction
    return None, None, None


def _comment(record: ET.Element) -> str | None:
    best = None
    for container in list(_find_all(record, "generalPublicComment")) + list(_find_all(record, "comment")):
        for v in _find_all(container, "value"):
            if v.text and v.text.strip():
                lang = v.get("lang", "")
                if lang == "fr":
                    return v.text.strip()
                best = best or v.text.strip()
    return best


def parse_datex(xml_bytes: bytes, source: str) -> list[Incident]:
    root = ET.fromstring(xml_bytes)
    incidents = []
    for situation in _find_all(root, "situation"):
        situation_id = situation.get("id", "")
        for record in situation:
            if _local(record.tag) != "situationRecord":
                continue
            record_type = record.get(XSI_TYPE, "").split(":")[-1]
            subtypes = [
                c.text.strip() for c in record
                if _local(c.tag).endswith("Type") and c.text and c.text.strip()
            ]
            lat, lon, geom_direction = _position(record)

            direction = None
            bound = _find_text(record, "directionBound")
            coded = _find_text(record, "alertCDirectionCoded")
            if bound:
                direction = f"bound:{bound}"
            elif geom_direction:
                direction = geom_direction
            elif coded:
                direction = f"alertc:{coded}"

            lanes = []
            for name in ("laneUsage", "lane", "carriageway"):
                for e in _find_all(record, name):
                    code = (e.text or "").strip()
                    if len(e) == 0 and code in KNOWN_LANES and code not in lanes:
                        lanes.append(code)
            restricted = _find_text(record, "numberOfLanesRestricted")

            incidents.append(Incident(
                source=source,
                record_id=record.get("id", ""),
                situation_id=situation_id,
                record_type=record_type,
                subtypes=subtypes,
                lat=lat,
                lon=lon,
                start_time=_parse_dt(_find_text(record, "overallStartTime"))
                or _parse_dt(_find_text(record, "situationRecordCreationTime")),
                end_time=_parse_dt(_find_text(record, "overallEndTime")),
                validity_status=_find_text(record, "validityStatus"),
                direction=direction,
                lanes=lanes,
                lanes_restricted=int(restricted) if restricted and restricted.isdigit() else None,
                comment=_comment(record),
            ))
    _logger.debug("%s : %d enregistrements DATEX lus", source, len(incidents))
    return incidents
