"""Téléchargement des flux de trafic."""
from __future__ import annotations

import logging
import os

import requests

from .datex import Incident, parse_datex

_logger = logging.getLogger(__name__)


class SourceError(Exception):
    pass


def fetch_source(name: str, cfg: dict, timeout: int = 30) -> list[Incident]:
    """Télécharge et lit un flux. Lève SourceError si le flux est inutilisable."""
    url = cfg.get("url") or os.environ.get(cfg.get("url_env", ""), "").strip()
    if not url:
        raise SourceError("URL du flux non configurée")
    auth = None
    if cfg.get("username_env"):
        user = os.environ.get(cfg["username_env"], "")
        pwd = os.environ.get(cfg.get("password_env", ""), "")
        if not user or not pwd:
            raise SourceError(f"identifiants manquants ({cfg['username_env']} / {cfg.get('password_env')})")
        auth = (user, pwd)
    try:
        resp = requests.get(url, auth=auth, timeout=timeout, headers={"Accept": "application/xml"})
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise SourceError(f"téléchargement impossible : {exc}") from None
    try:
        return parse_datex(resp.content, name)
    except Exception as exc:  # XML invalide ou format inattendu
        raise SourceError(f"flux illisible : {exc}") from None
