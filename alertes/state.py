"""Mémoire des incidents déjà notifiés (state.json)."""
from __future__ import annotations

import json
import logging
from pathlib import Path

_logger = logging.getLogger(__name__)


class State:
    """Structure : {source: {record_id: {"notified_at": ..., "zone": ...}}}."""

    def __init__(self, data: dict | None = None):
        self.data: dict[str, dict[str, dict]] = data or {}
        self._initial = json.dumps(self.data, sort_keys=True)

    @classmethod
    def load(cls, path: str | Path) -> "State":
        path = Path(path)
        if not path.exists():
            return cls()
        try:
            return cls(json.loads(path.read_text(encoding="utf-8") or "{}"))
        except (json.JSONDecodeError, OSError) as exc:
            _logger.error("state.json illisible (%s) : on repart d'un état vide", exc)
            return cls()

    def is_known(self, source: str, record_id: str) -> bool:
        return record_id in self.data.get(source, {})

    def mark(self, source: str, record_id: str, info: dict) -> None:
        self.data.setdefault(source, {})[record_id] = info

    def prune(self, source: str, present_ids: set[str]) -> int:
        """Oublie les incidents de cette source qui ne sont plus dans le flux."""
        known = self.data.get(source, {})
        gone = [rid for rid in known if rid not in present_ids]
        for rid in gone:
            del known[rid]
        return len(gone)

    @property
    def changed(self) -> bool:
        return json.dumps(self.data, sort_keys=True) != self._initial

    def save(self, path: str | Path) -> bool:
        if not self.changed:
            return False
        Path(path).write_text(json.dumps(self.data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        self._initial = json.dumps(self.data, sort_keys=True)
        return True
