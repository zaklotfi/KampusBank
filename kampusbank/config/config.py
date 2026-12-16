"""Lecture de kampusbank.toml (EC7).

Bloc B. Les dataclasses ci-dessous sont le CONTRAT : les autres blocs
reçoivent un objet Config et ne lisent jamais le fichier eux-mêmes.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from kampusbank.domaine.exceptions import ConfigurationError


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
    # Taux annuels par code de type de compte, en fraction (Decimal("0.03") = 3 %).
    # Un type absent n'est pas rémunéré.
    taux_interets: dict[str, Decimal] = field(default_factory=dict)


def charger_config(chemin: Path) -> Config:
    """Lit le fichier TOML avec tomllib et renvoie un objet Config.

    Lève ConfigurationError si le fichier est absent ou incomplet.
    """
    try:
        with chemin.open("rb") as fichier:
            donnees = tomllib.load(fichier)
    except FileNotFoundError:
        raise ConfigurationError(f"Fichier de configuration introuvable : {chemin}") from None
    except (OSError, tomllib.TOMLDecodeError) as erreur:
        raise ConfigurationError(f"Fichier de configuration illisible : {erreur}") from erreur

    persistance = _section(donnees, "persistance")
    securite = _section(donnees, "securite")
    admin = _section(donnees, "admin_initial")

    type_persistance = _lire(persistance, "persistance", "type", str)
    if type_persistance not in ("json", "mysql"):
        raise ConfigurationError(
            f"persistance.type doit valoir \"json\" ou \"mysql\", pas \"{type_persistance}\"."
        )

    mysql: MySQLConfig | None = None
    if type_persistance == "mysql":
        section_mysql = _section(donnees, "mysql")
        mysql = MySQLConfig(
            hote=_lire(section_mysql, "mysql", "hote", str),
            port=_lire(section_mysql, "mysql", "port", int),
            utilisateur=_lire(section_mysql, "mysql", "utilisateur", str),
            mot_de_passe=_lire(section_mysql, "mysql", "mot_de_passe", str),
            base=_lire(section_mysql, "mysql", "base", str),
        )

    max_echecs = _lire(securite, "securite", "max_echecs_connexion", int)
    duree_blocage = _lire(securite, "securite", "duree_blocage_minutes", int)
    if max_echecs <= 0 or duree_blocage <= 0:
        raise ConfigurationError("Les valeurs de [securite] doivent être strictement positives.")

    return Config(
        type_persistance=type_persistance,
        fichier_donnees=Path(_lire(persistance, "persistance", "fichier_donnees", str)),
        max_echecs_connexion=max_echecs,
        duree_blocage_minutes=duree_blocage,
        admin_initial=AdminInitial(
            nom=_lire(admin, "admin_initial", "nom", str),
            prenom=_lire(admin, "admin_initial", "prenom", str),
            email=_lire(admin, "admin_initial", "email", str),
            telephone=_lire(admin, "admin_initial", "telephone", str),
            adresse=_lire(admin, "admin_initial", "adresse", str),
            date_naissance=_lire(admin, "admin_initial", "date_naissance", date),
            mot_de_passe=_lire(admin, "admin_initial", "mot_de_passe", str),
        ),
        mysql=mysql,
        taux_interets=_lire_taux(donnees.get("interets", {})),
    )


def _lire_taux(section: Any) -> dict[str, Decimal]:
    """Section [interets] facultative : CODE_DU_TYPE = taux en pourcentage (3 = 3 %)."""
    if not isinstance(section, dict):
        raise ConfigurationError("La section [interets] doit contenir des taux.")
    taux: dict[str, Decimal] = {}
    for code, valeur in section.items():
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float, str)):
            raise ConfigurationError(f"Taux interets.{code} : nombre attendu.")
        try:
            pourcentage = Decimal(str(valeur))
        except InvalidOperation:
            raise ConfigurationError(f"Taux interets.{code} illisible : {valeur}.") from None
        if not Decimal(0) <= pourcentage <= Decimal(100):
            raise ConfigurationError(f"Taux interets.{code} : entre 0 et 100 attendu.")
        taux[code] = pourcentage / 100
    return taux


def _section(donnees: dict[str, Any], nom: str) -> dict[str, Any]:
    """Renvoie la section [nom] du TOML, ou lève ConfigurationError si elle manque."""
    section = donnees.get(nom)
    if not isinstance(section, dict):
        raise ConfigurationError(f"Section [{nom}] absente de la configuration.")
    return section


def _lire[T](section: dict[str, Any], nom_section: str, cle: str, type_attendu: type[T]) -> T:
    """Lit une clé obligatoire en vérifiant son type, sinon ConfigurationError."""
    if cle not in section:
        raise ConfigurationError(f"Clé {nom_section}.{cle} absente de la configuration.")
    valeur = section[cle]
    # bool est une sous-classe de int : on ne l'accepte pas comme nombre
    if not isinstance(valeur, type_attendu) or (type_attendu is int and isinstance(valeur, bool)):
        raise ConfigurationError(
            f"Clé {nom_section}.{cle} : {type_attendu.__name__} attendu, "
            f"{type(valeur).__name__} trouvé."
        )
    return valeur
