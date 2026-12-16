"""Base commune des contrôleurs : un seul endroit attrape les erreurs métier (EC4)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from kampusbank.domaine.exceptions import KampusBankError, ValidationError


class Vue(Protocol):
    """Ce que toute vue sait faire. Un contrôleur ne connaît que cette interface."""

    def afficher_erreur(self, message: str) -> None:
        """Montre un message d'erreur."""

    def afficher_succes(self, message: str) -> None:
        """Montre un message de réussite."""

    def confirmer(self, titre: str, question: str) -> bool:
        """Pose une question oui/non."""


class Controleur[V: Vue]:
    """Relie une vue aux services."""

    _vue: V

    def attacher(self, vue: V) -> None:
        """Donne sa vue au contrôleur (la vue est créée après lui)."""
        self._vue = vue

    @contextmanager
    def _erreurs_affichees(self) -> Iterator[None]:
        """Affiche le message de toute KampusBankError levée dans le bloc with (EC4).

        Les autres exceptions sont des bugs : elles ne sont pas attrapées ici.
        """
        try:
            yield
        except KampusBankError as erreur:
            self._vue.afficher_erreur(str(erreur) or type(erreur).__name__)

    @staticmethod
    def _exiger_selection(identifiant: int | None, quoi: str) -> int:
        """Renvoie l'identifiant choisi dans la vue, ou lève une erreur affichable."""
        if identifiant is None:
            raise ValidationError(f"Sélectionnez d'abord {quoi}.")
        return identifiant
