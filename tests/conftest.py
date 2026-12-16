"""Fixtures partagées. Aucune ne touche au vrai fichier de données (EC9)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pytest

from kampusbank.config import AdminInitial, Config
from kampusbank.domaine import CompteCourant, User
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    MontantInvalideError,
    NonConnecteError,
)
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


@pytest.fixture
def autre_client(depot: DepotMemoire, client: User) -> User:
    """Un deuxième client, pour les virements par IBAN et les accès refusés."""
    user = User(
        id=depot.prochain_id_user(),
        nom="Martin",
        prenom="Bob",
        email="bob@test.fr",
        telephone="0698765432",
        adresse="3 rue des Tests",
        date_naissance=date(1999, 3, 2),
        mot_de_passe_hash="hash-factice",
    )
    depot.sauver_user(user)
    return user


class HorlogeTest:
    """Horloge qu'on fait avancer à la main (injectée dans les services)."""

    def __init__(self, depart: datetime = HEURE_FIXE) -> None:
        self.maintenant = depart

    def __call__(self) -> datetime:
        return self.maintenant

    def avancer(self, **duree: float) -> None:
        """Ex. : horloge.avancer(days=1)."""
        self.maintenant += timedelta(**duree)


@pytest.fixture
def horloge() -> HorlogeTest:
    """Horloge fixée au 1er décembre 2026, 10 h."""
    return HorlogeTest()


# ---------------------------------------------------------------------------
# Remplaçants PROVISOIRES du travail d'Abdallah (blocs B et D1).
# Ils permettent de tester les blocs A et D2 dès maintenant.
# À SUPPRIMER quand Session.exiger_connexion et valider_montant seront écrits :
# il suffira alors d'utiliser la vraie Session et la vraie validation.
# ---------------------------------------------------------------------------
class SessionDeTest(Session):
    """Session avec un contrôle d'accès minimal (RG2)."""

    def exiger_connexion(self) -> User:
        if self.utilisateur is None:
            raise NonConnecteError("Vous devez être connecté.")
        return self.utilisateur

    def exiger_admin(self) -> User:
        user = self.exiger_connexion()
        if not user.admin:
            raise AccesRefuseError("Action réservée aux administrateurs.")
        return user


def _valider_montant_provisoire(montant: Decimal | str) -> Decimal:
    """Version minimale de RG17 (positif, 2 décimales maximum)."""
    try:
        valeur = Decimal(str(montant).replace(",", "."))
    except InvalidOperation:
        raise MontantInvalideError("Montant illisible.") from None
    exposant = valeur.as_tuple().exponent
    if valeur <= 0 or (isinstance(exposant, int) and exposant < -2):
        raise MontantInvalideError("Montant positif avec 2 décimales maximum.")
    return valeur


@pytest.fixture
def validation_provisoire(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Remplace valider_montant tant que le bloc B n'est pas fait."""
    from kampusbank.service import validation

    try:
        validation.valider_montant(Decimal("1.00"))
    except NotImplementedError:
        monkeypatch.setattr(validation, "valider_montant", _valider_montant_provisoire)
    yield


@pytest.fixture
def session_client(client: User) -> SessionDeTest:
    """Session où client est connecté."""
    session = SessionDeTest()
    session.ouvrir(client)
    return session
