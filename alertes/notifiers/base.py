"""Interface commune d'envoi de notifications."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class NotifierError(Exception):
    pass


@dataclass(frozen=True)
class Button:
    """Bouton-lien affiché sous la notification (libellé déjà traduit)."""
    label: str
    url: str


class Notifier(ABC):
    @abstractmethod
    def send(
        self,
        title: str,
        message: str,
        map_url: str | None = None,
        camera_url: str | None = None,
        priority: str = "high",
        image_url: str | None = None,
        buttons: list[Button] | None = None,
    ) -> None:
        """Envoie une notification. Lève NotifierError en cas d'échec.

        map_url : lien ouvert en touchant la notification.
        camera_url : lien caméra (à afficher si aucun bouton ne le contient déjà).
        buttons : boutons-liens dans l'ordre d'affichage.
        """
