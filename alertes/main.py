"""Point d'entrée : python check.py [--test] [--dry-run] [--config config.yaml]."""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from . import enrich
from .datex import parse_datex
from .filters import Zone, is_active, matches_type, nearest_depot, nearest_zone
from .i18n import Translator
from .message import build_message, build_title
from .notifiers import Button, NotifierError, build_notifier
from .sources import SourceError, fetch_source
from .state import State

_logger = logging.getLogger("alertes")


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def build_translator(config: dict) -> Translator:
    recipient = config.get("recipient") or {}
    return Translator(config.get("language", "fr"), recipient.get("name", ""))


def nav_buttons(lat: float, lon: float, tr: Translator, camera_url: str | None = None) -> list[Button]:
    buttons = [Button(tr("btn_navigation"), enrich.navigation_url(lat, lon)),
               Button(tr("btn_waze"), enrich.waze_url(lat, lon))]
    buttons.append(Button(tr("btn_camera"), camera_url) if camera_url
                   else Button(tr("btn_map"), enrich.map_url(lat, lon)))
    return buttons


def send_test(config: dict) -> int:
    notifier = build_notifier(config)
    tr = build_translator(config)
    lat, lon = config["zones"][0]["lat"], config["zones"][0]["lon"]
    notifier.send(
        title=tr("test_title"),
        message=tr("test_message"),
        map_url=enrich.map_url(lat, lon),
        priority="default",
        buttons=nav_buttons(lat, lon, tr),
    )
    _logger.info("Notification de test envoyée")
    return 0


def run(config: dict, base_dir: Path, dry_run: bool = False, source_files: dict[str, Path] | None = None) -> int:
    source_files = source_files or {}
    zones = [Zone(**z) for z in config.get("zones", [])]
    incident_types = config.get("incident_types", {})
    state_path = base_dir / config.get("state_file", "state.json")
    state = State.load(state_path)
    cam_cfg = config.get("cameras", {})
    cameras = enrich.load_cameras(base_dir / cam_cfg.get("file", "cameras.yaml"))
    geo_cfg = config.get("geocoding", {})
    tz = config.get("timezone", "Europe/Brussels")
    tr = build_translator(config)
    notifier_cfg = config.get(config.get("notifier", "ntfy"), {})
    priority = notifier_cfg.get("priority", "high")
    priority_by_subtype = notifier_cfg.get("priority_by_subtype") or {}
    depots = config.get("depots") or []
    max_age = config.get("max_age_minutes")
    notifier = None if dry_run else build_notifier(config)
    now = datetime.now(timezone.utc)
    sent = 0

    for name, cfg in (config.get("sources") or {}).items():
        if not cfg.get("enabled", False):
            _logger.info("[%s] source désactivée", name)
            continue
        try:
            if name in source_files:
                incidents = parse_datex(source_files[name].read_bytes(), name)
            else:
                incidents = fetch_source(name, cfg, timeout=config.get("http_timeout_s", 30))
        except (SourceError, OSError) as exc:
            _logger.error("[%s] flux indisponible : %s — on continue avec les autres", name, exc)
            continue

        present_ids = {i.record_id for i in incidents}
        removed = state.prune(name, present_ids)
        candidates = [i for i in incidents if matches_type(i, incident_types) and is_active(i, now)]
        _logger.info("[%s] %d enregistrements, %d du type recherché, %d anciens oubliés",
                     name, len(incidents), len(candidates), removed)

        for incident in candidates:
            hit = nearest_zone(incident, zones)
            if hit is None:
                continue
            zone, distance = hit
            if state.is_known(name, incident.record_id):
                _logger.info("[%s] %s déjà notifié", name, incident.record_id)
                continue
            if max_age and incident.start_time and (now - incident.start_time).total_seconds() > max_age * 60:
                _logger.info("[%s] %s ignoré : signalé depuis plus de %d min", name, incident.record_id, max_age)
                state.mark(name, incident.record_id, {"skipped": "trop ancien", "zone": zone.name})
                continue

            road = None
            if geo_cfg.get("enabled", True):
                road = enrich.road_name(incident.lat, incident.lon, geo_cfg.get("user_agent", "alertes-depannage/1.0"))
                time.sleep(1)  # politique d'usage Nominatim : 1 requête/seconde
            cam = enrich.nearest_camera(incident.lat, incident.lon, cameras, cam_cfg.get("max_distance_km", 2))
            if cam:
                camera, cam_dist = cam
                camera_url = camera.url
                image_url = camera.image_url if camera.image_allowed else None
                camera_text = tr("camera", camera=tr.isolate(camera.name), km=f"{cam_dist:.1f}")
            else:
                camera_url = cfg.get("cameras_page")
                image_url = None
                camera_text = tr("no_camera_link") if camera_url else tr("no_camera")

            depot_hit = nearest_depot(incident.lat, incident.lon, depots)
            incident_priority = next((priority_by_subtype[s] for s in incident.subtypes if s in priority_by_subtype),
                                     priority)

            title = build_title(incident, zone.display_name, tr)
            message = build_message(incident, zone.display_name, distance, road, camera_text,
                                    cfg.get("attribution", name), tr, tz=tz, now=now, nearest_depot=depot_hit)
            if dry_run:
                print(f"--- [DRY RUN] priorité={incident_priority}\n{title}\n{message}\n")
            else:
                try:
                    notifier.send(
                        title=title,
                        message=message,
                        map_url=enrich.map_url(incident.lat, incident.lon),
                        camera_url=camera_url,
                        priority=incident_priority,
                        image_url=image_url,
                        buttons=nav_buttons(incident.lat, incident.lon, tr, camera_url),
                    )
                except NotifierError as exc:
                    _logger.error("[%s] %s non notifié : %s (nouvel essai au prochain passage)",
                                  name, incident.record_id, exc)
                    continue
            _logger.info("[%s] ALERTE %s : %s (%s, %.1f km)", name, "simulée" if dry_run else "envoyée",
                         title, incident.record_id, distance)
            sent += 1
            state.mark(name, incident.record_id, {"notified_at": now.isoformat(timespec="seconds"), "zone": zone.name})

    if dry_run:
        _logger.info("Mode dry-run : state.json non modifié")
    elif state.save(state_path):
        _logger.info("state.json mis à jour")
    _logger.info("Terminé : %d alerte(s)", sent)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Alertes véhicules en panne (Louvain / Wavre)")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--test", action="store_true", help="envoie seulement une notification de test")
    parser.add_argument("--dry-run", action="store_true", help="affiche les alertes sans les envoyer")
    parser.add_argument("--source-file", action="append", default=[], metavar="SOURCE=FICHIER",
                        help="lit un fichier XML local au lieu de télécharger le flux")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    config_path = Path(args.config).resolve()
    try:
        config = load_config(config_path)
    except (OSError, yaml.YAMLError) as exc:
        _logger.error("configuration illisible : %s", exc)
        return 2

    try:
        if args.test or os.environ.get("TEST_NOTIFICATION", "").lower() in ("1", "true", "yes"):
            return send_test(config)
        files = dict(item.split("=", 1) for item in args.source_file)
        return run(config, config_path.parent, dry_run=args.dry_run,
                   source_files={k: Path(v) for k, v in files.items()})
    except NotifierError as exc:
        _logger.error("notification impossible : %s", exc)
        return 1
    except ValueError as exc:
        _logger.error("configuration invalide : %s", exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
