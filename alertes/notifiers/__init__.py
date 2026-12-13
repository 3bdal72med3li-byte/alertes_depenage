"""Choix du canal de notification selon config.yaml (clé « notifier »)."""
from __future__ import annotations

import os

from .base import Button, Notifier, NotifierError
from .ntfy import NtfyNotifier


def build_notifier(config: dict) -> Notifier:
    kind = config.get("notifier", "ntfy")
    if kind == "ntfy":
        ntfy_cfg = config.get("ntfy", {})
        return NtfyNotifier(
            topic=os.environ.get("NTFY_TOPIC", "").strip(),
            server=ntfy_cfg.get("server", "https://ntfy.sh"),
            tags=ntfy_cfg.get("tags", []),
        )
    # Emplacement prévu pour Telegram : créer notifiers/telegram.py avec une classe
    # TelegramNotifier(Notifier) puis l'instancier ici (voir README).
    raise NotifierError(f"canal de notification inconnu ou non implémenté : {kind!r}")


__all__ = ["Button", "Notifier", "NotifierError", "build_notifier"]
