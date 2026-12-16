"""Fixtures partagées. Aucune ne touche au vrai fichier de données (EC9)."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from kampusbank.config import AdminInitial, Config
from kampusbank.domaine import CompteCourant, User
from kampusbank.persistance import DepotMemoire
from kampusbank.service import Session

HEURE_FIXE = datetime(2026, 12, 1, 10, 0, 0)


@pytest.fixture
def config(tmp_path: Path) -> Config:
    """Config de test, avec un fichier de données dans un dossier temporaire."""
    return Config(
        type_persistance="json",
        fichier_donnees=tmp_path / "donnees.json",
        max_echecs_connexion=5,
        duree_blocage_minutes=15,
        admin_initial=AdminInitial(
            nom="Admin",
            prenom="Test",
            email="admin@test.fr",
            telephone="0100000000",
            adresse="1 rue du Test",
            date_naissance=date(1990, 1, 1),
            mot_de_passe="Admin1234",
        ),
    )


@pytest.fixture
def depot() -> DepotMemoire:
    """Dépôt en mémoire, vide."""
    return DepotMemoire()


@pytest.fixture
def session() -> Session:
    """Session sans utilisateur connecté."""
    return Session()


@pytest.fixture
def client(depot: DepotMemoire) -> User:
    """Un client déjà enregistré (le hash est factice : pas besoin de bcrypt ici)."""
    user = User(
        id=depot.prochain_id_user(),
        nom="Dupont",
        prenom="Alice",
        email="alice@test.fr",
        telephone="0612345678",
        adresse="2 rue des Tests",
        date_naissance=date(2000, 5, 17),
        mot_de_passe_hash="hash-factice",
    )
    depot.sauver_user(user)
    return user


@pytest.fixture
def compte_courant(depot: DepotMemoire, client: User) -> CompteCourant:
    """Un compte courant vide appartenant à client."""
    compte = CompteCourant(
        id=depot.prochain_id_compte(),
        proprietaire_id=client.id,
        iban="FR76-KPBK-0000-0000-0000-0001-000",
        date_creation=HEURE_FIXE,
    )
    depot.sauver_compte(compte)
    return compte
