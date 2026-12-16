"""Lecture de kampusbank.toml (EC7).

Bloc B. Les dataclasses ci-dessous sont le CONTRAT : les autres blocs
reçoivent un objet Config et ne lisent jamais le fichier eux-mêmes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class AdminInitial:
    """Administrateur créé au premier lancement s'il n'existe pas."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: date
    mot_de_passe: str


@dataclass(frozen=True)
class MySQLConfig:
    """Paramètres de connexion MySQL (optionnel)."""

    hote: str
    port: int
    utilisateur: str
    mot_de_passe: str
    base: str


@dataclass(frozen=True)
class Config:
    """Paramètres de l'application, lus dans kampusbank.toml."""

    type_persistance: str  # "json" ou "mysql"
    fichier_donnees: Path
    max_echecs_connexion: int  # RG3
    duree_blocage_minutes: int  # RG3
    admin_initial: AdminInitial
    mysql: MySQLConfig | None = None


def charger_config(chemin: Path) -> Config:
    """Lit le fichier TOML avec tomllib et renvoie un objet Config.

    Lève ConfigurationError si le fichier est absent ou incomplet.
    À implémenter : bloc B.
    """
    raise NotImplementedError("Bloc B : charger_config")
