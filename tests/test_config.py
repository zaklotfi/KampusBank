"""Tests du bloc B : lecture de kampusbank.toml (EC7)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from kampusbank.config.config import charger_config
from kampusbank.domaine.exceptions import ConfigurationError

RACINE = Path(__file__).resolve().parent.parent

TOML_VALIDE = """
[persistance]
type = "json"
fichier_donnees = "data/test.json"

[securite]
max_echecs_connexion = 3
duree_blocage_minutes = 10

[admin_initial]
nom = "Admin"
prenom = "Test"
email = "admin@test.fr"
telephone = "0100000000"
adresse = "1 rue du Test"
date_naissance = 1990-01-01
mot_de_passe = "Admin1234"
"""


def ecrire(tmp_path: Path, contenu: str) -> Path:
    chemin = tmp_path / "kampusbank.toml"
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


def test_fichier_du_depot_se_charge() -> None:
    config = charger_config(RACINE / "kampusbank.toml")
    assert config.type_persistance == "json"
    assert config.max_echecs_connexion == 5
    assert config.duree_blocage_minutes == 15
    assert config.mysql is None


def test_valeurs_lues(tmp_path: Path) -> None:
    config = charger_config(ecrire(tmp_path, TOML_VALIDE))
    assert config.fichier_donnees == Path("data/test.json")
    assert config.max_echecs_connexion == 3
    assert config.duree_blocage_minutes == 10
    assert config.admin_initial.email == "admin@test.fr"
    assert config.admin_initial.date_naissance == date(1990, 1, 1)


def test_mysql_lu_si_choisi(tmp_path: Path) -> None:
    contenu = TOML_VALIDE.replace('type = "json"', 'type = "mysql"') + """
[mysql]
hote = "localhost"
port = 3306
utilisateur = "kb"
mot_de_passe = ""
base = "kampusbank"
"""
    config = charger_config(ecrire(tmp_path, contenu))
    assert config.mysql is not None
    assert config.mysql.port == 3306


def test_fichier_absent(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="introuvable"):
        charger_config(tmp_path / "absent.toml")


def test_fichier_illisible(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="illisible"):
        charger_config(ecrire(tmp_path, "[persistance\ntype ="))


@pytest.mark.parametrize(
    ("a_remplacer", "par", "message"),
    [
        ("[securite]", "[autre]", r"\[securite\]"),
        ("max_echecs_connexion = 3", "", "max_echecs_connexion"),
        ("max_echecs_connexion = 3", 'max_echecs_connexion = "3"', "int attendu"),
        ("max_echecs_connexion = 3", "max_echecs_connexion = true", "int attendu"),
        ("duree_blocage_minutes = 10", "duree_blocage_minutes = 0", "positives"),
        ('type = "json"', 'type = "csv"', "persistance.type"),
        ('type = "json"', 'type = "mysql"', r"\[mysql\]"),
        ("date_naissance = 1990-01-01", 'date_naissance = "1990"', "date attendu"),
    ],
    ids=["section-absente", "cle-absente", "texte-au-lieu-d-entier", "booleen",
         "zero", "type-inconnu", "mysql-sans-section", "date-en-texte"],
)
def test_fichier_incomplet(tmp_path: Path, a_remplacer: str, par: str, message: str) -> None:
    with pytest.raises(ConfigurationError, match=message):
        charger_config(ecrire(tmp_path, TOML_VALIDE.replace(a_remplacer, par)))
