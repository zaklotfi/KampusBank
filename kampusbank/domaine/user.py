"""Classe User (section 4.1).

Le constructeur est le CONTRAT. Le domaine ne valide pas l'email ni le
téléphone : c'est le module service/validation.py (EC5) qui le fait avant.
"""

from __future__ import annotations

from datetime import date, datetime


class User:
    """Utilisateur de KampusBank : client ou administrateur."""

    def __init__(
        self,
        id: int,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe_hash: str,
        admin: bool = False,
        echecs_connexion: int = 0,
        bloque_jusqu_a: datetime | None = None,
    ) -> None:
        self._id = id
        self.nom = nom
        self.prenom = prenom
        self.email = email
        self.telephone = telephone
        self.adresse = adresse
        self.date_naissance = date_naissance
        self._mot_de_passe_hash = mot_de_passe_hash
        self._admin = admin
        # RG3 : utilisés par AuthService, enregistrés par le dépôt.
        self.echecs_connexion = echecs_connexion
        self.bloque_jusqu_a = bloque_jusqu_a

    @property
    def id(self) -> int:
        """Identifiant unique."""
        return self._id

    @property
    def mot_de_passe_hash(self) -> str:
        """Hash bcrypt du mot de passe (jamais le mot de passe en clair)."""
        return self._mot_de_passe_hash

    @property
    def admin(self) -> bool:
        """Vrai si l'utilisateur est administrateur."""
        return self._admin

    def changer_mot_de_passe_hash(self, nouveau_hash: str) -> None:
        """Remplace le hash du mot de passe (le hachage est fait par le service)."""
        self._mot_de_passe_hash = nouveau_hash

    @property
    def nom_complet(self) -> str:
        """Prénom et nom, pour l'affichage."""
        return f"{self.prenom} {self.nom}"

    def __repr__(self) -> str:
        return f"User(id={self._id}, email={self.email!r}, admin={self._admin})"
