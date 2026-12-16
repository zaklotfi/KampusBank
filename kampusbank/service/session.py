"""Session : l'utilisateur connecté (un seul à la fois) et le contrôle d'accès (RG2).

Partagée par tous les services, qui la reçoivent dans leur constructeur.
"""

from __future__ import annotations

from kampusbank.domaine import User
from kampusbank.domaine.exceptions import AccesRefuseError, NonConnecteError


class Session:
    """Garde l'utilisateur connecté."""

    def __init__(self) -> None:
        self._utilisateur: User | None = None

    @property
    def utilisateur(self) -> User | None:
        """Utilisateur connecté, ou None."""
        return self._utilisateur

    def ouvrir(self, user: User) -> None:
        """Enregistre user comme utilisateur connecté."""
        self._utilisateur = user

    def fermer(self) -> None:
        """Déconnecte l'utilisateur."""
        self._utilisateur = None

    def exiger_connexion(self) -> User:
        """RG2 : renvoie l'utilisateur connecté, sinon lève NonConnecteError."""
        if self._utilisateur is None:
            raise NonConnecteError("Vous devez être connecté pour faire cette action.")
        return self._utilisateur

    def exiger_admin(self) -> User:
        """RG2 : renvoie l'admin connecté, sinon NonConnecteError ou AccesRefuseError."""
        utilisateur = self.exiger_connexion()
        if not utilisateur.admin:
            raise AccesRefuseError("Action réservée aux administrateurs.")
        return utilisateur
