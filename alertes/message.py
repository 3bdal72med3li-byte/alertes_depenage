"""Mise en forme du titre et du texte des alertes (textes fixes dans i18n.py)."""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .datex import Incident
from .i18n import Translator


def incident_label(incident: Incident, tr: Translator) -> str:
    subtypes = tr.table("subtypes")
    for s in incident.subtypes:
        if s in subtypes:
            return subtypes[s]
    return tr.table("record_types").get(incident.record_type, incident.record_type)


def direction_label(code: str | None, tr: Translator) -> str | None:
    if not code or ":" not in code:
        return None
    kind, value = code.split(":", 1)
    if kind == "bearing":
        return tr.table("bearings")[int(value) % 8]
    if kind == "bound":
        return tr.table("bounds").get(value, value)
    if kind == "alertc":
        return tr.table("alertc").get(value, value)
    return None


def build_title(incident: Incident, zone_label: str, tr: Translator) -> str:
    return tr("title", label=incident_label(incident, tr), zone=zone_label)


def _duration(minutes: int, tr: Translator) -> str:
    if minutes < 60:
        return tr("minutes", m=minutes)
    return tr("hours", h=minutes // 60, m=minutes % 60)


def build_message(
    incident: Incident,
    zone_label: str,
    distance_km: float,
    road: str | None,
    camera_text: str,
    attribution: str,
    tr: Translator,
    tz: str = "Europe/Brussels",
    now: datetime | None = None,
    nearest_depot: tuple[str, float] | None = None,
) -> str:
    now = now or datetime.now(timezone.utc)
    local = ZoneInfo(tz)
    iso = tr.isolate
    lines = [tr("road", value=iso(road) if road else tr("road_unknown"))]
    direction = direction_label(incident.direction, tr)
    if direction:
        lines.append(tr("direction", value=direction))
    if incident.lanes:
        lanes = tr.table("lanes")
        lines.append(tr("lane", value="، ".join(lanes[c] for c in incident.lanes) if tr.texts["rtl"]
                        else ", ".join(lanes[c] for c in incident.lanes)))
    elif incident.lanes_restricted:
        lines.append(tr("lanes_restricted", value=incident.lanes_restricted))
    if incident.start_time:
        age = max(0, int((now - incident.start_time).total_seconds() // 60))
        lines.append(tr("start", time=iso(f"{incident.start_time.astimezone(local):%H:%M}"), age=_duration(age, tr)))
        if age >= 60:
            lines.append(tr("stale"))
    if incident.end_time:
        remaining = max(0, int((incident.end_time - now).total_seconds() // 60))
        lines.append(tr("end", time=iso(f"{incident.end_time.astimezone(local):%H:%M}"),
                        remaining=_duration(remaining, tr)))
    if nearest_depot:
        depot_label, depot_km = nearest_depot
        lines.append(tr("depot_distance", km=f"{depot_km:.1f}", depot=depot_label))
    lines.append(tr("zone_distance", km=f"{distance_km:.1f}", zone=zone_label))
    lines.append(camera_text)
    if incident.comment:
        lines.append(tr("info", value=iso(incident.comment)))
    lines.append(tr("source", value=iso(attribution)))
    return "\n".join(lines)
