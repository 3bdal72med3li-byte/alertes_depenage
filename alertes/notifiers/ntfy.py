"""Envoi via ntfy (https://ntfy.sh)."""
from __future__ import annotations

from email.header import Header

import requests

from .base import Button, Notifier, NotifierError

PRIORITIES = {"min", "low", "default", "high", "urgent", "max", "1", "2", "3", "4", "5"}


def _header(value: str) -> str:
    """Les en-têtes HTTP sont en ASCII : on encode les accents en RFC 2047, que ntfy décode."""
    try:
        value.encode("ascii")
        return value
    except UnicodeEncodeError:
        return Header(value, "utf-8").encode(maxlinelen=10_000)


def _action_url(url: str) -> str:
    # La virgule sépare les champs d'une action ntfy : on l'encode dans les URLs.
    return url.replace(",", "%2C")


class NtfyNotifier(Notifier):
    def __init__(self, topic: str, server: str = "https://ntfy.sh", tags: list[str] | None = None, timeout: int = 15):
        if not topic:
            raise NotifierError("NTFY_TOPIC est vide : définis la variable d'environnement / le secret GitHub")
        self._url = f"{server.rstrip('/')}/{topic}"
        self._tags = tags or []
        self._timeout = timeout

    def send(self, title, message, map_url=None, camera_url=None, priority="high", image_url=None, buttons=None):
        headers = {
            "Title": _header(title),
            "Priority": priority if priority in PRIORITIES else "high",
        }
        if self._tags:
            headers["Tags"] = ",".join(self._tags)
        if map_url:
            headers["Click"] = map_url
        buttons = list(buttons or [])
        if camera_url and all(b.url != camera_url for b in buttons):
            buttons.append(Button("📷", camera_url))
        if buttons:
            # ntfy affiche au maximum 3 boutons
            headers["Actions"] = _header("; ".join(f"view, {b.label}, {_action_url(b.url)}" for b in buttons[:3]))
        if image_url:
            headers["Attach"] = image_url
        try:
            resp = requests.post(self._url, data=message.encode("utf-8"), headers=headers, timeout=self._timeout)
            resp.raise_for_status()
        except requests.RequestException as exc:
            # Ne jamais logguer l'URL : elle contient le nom secret du canal.
            status = getattr(getattr(exc, "response", None), "status_code", None)
            raise NotifierError(f"échec de l'envoi ntfy ({type(exc).__name__}, statut HTTP {status})") from None
