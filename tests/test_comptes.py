"""Tests de CompteService (RG2, RG4, RG5, RG6)."""

from __future__ import annotations

import re
from decimal import Decimal

import pytest

from kampusbank.domaine import CompteCourant, LivretA, User
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    CompteIntrouvableError,
    NonConnecteError,
    SoldeNonNulError,
    TypeCompteInconnuError,
)
from kampusbank.persistance import DepotMemoire
from kampusbank.service import CompteService

from .conftest import HEURE_FIXE, HorlogeTest, SessionDeTest


@pytest.fixture
def service(depot: DepotMemoire, session_client: SessionDeTest, horloge: HorlogeTest) -> CompteService:
    return CompteService(depot, session_client, horloge)


def test_types_disponibles(service: CompteService) -> None:
    assert service.types_disponibles() == {
        "COURANT": "Compte courant",
        "LIVRET_A": "Livret A",
        "PEL": "PEL",
    }


def test_ouvrir_un_compte(service: CompteService, client: User) -> None:
    compte = service.ouvrir_compte("LIVRET_A")
    assert isinstance(compte, LivretA)
    assert compte.proprietaire_id == client.id
    assert compte.solde == Decimal("0.00")
    assert compte.date_creation == HEURE_FIXE
    assert re.match(r"^FR76-KPBK-(\d{4}-){4}\d{3}$", compte.iban)


def test_plusieurs_comptes_et_iban_differents(service: CompteService) -> None:
    """RG4 et RG5."""
    comptes = [service.ouvrir_compte(code) for code in ("COURANT", "LIVRET_A", "PEL", "COURANT")]
    assert len(service.lister_mes_comptes()) == 4
    assert len({c.iban for c in comptes}) == 4
    assert len({c.id for c in comptes}) == 4


def test_type_inconnu(service: CompteService) -> None:
    with pytest.raises(TypeCompteInconnuError):
        service.ouvrir_compte("ASSURANCE_VIE")


def test_lister_ne_montre_que_mes_comptes(
    service: CompteService, depot: DepotMemoire, autre_client: User
) -> None:
    depot.sauver_compte(CompteCourant(99, autre_client.id, "FR76-KPBK-9", HEURE_FIXE))
    mien = service.ouvrir_compte("COURANT")
    assert service.lister_mes_comptes() == [mien]


def test_detail_du_compte_d_un_autre_refuse(
    service: CompteService, depot: DepotMemoire, autre_client: User
) -> None:
    depot.sauver_compte(CompteCourant(99, autre_client.id, "FR76-KPBK-9", HEURE_FIXE))
    with pytest.raises(AccesRefuseError):
        service.detail_compte(99)


def test_detail_compte_inexistant(service: CompteService) -> None:
    with pytest.raises(CompteIntrouvableError):
        service.detail_compte(1234)


def test_supprimer_compte_vide(service: CompteService) -> None:
    compte = service.ouvrir_compte("PEL")
    service.supprimer_compte(compte.id)
    assert service.lister_mes_comptes() == []


def test_supprimer_compte_non_vide_refuse(service: CompteService, depot: DepotMemoire) -> None:
    """RG6."""
    compte = service.ouvrir_compte("COURANT")
    compte.crediter(Decimal("0.01"))
    with pytest.raises(SoldeNonNulError):
        service.supprimer_compte(compte.id)
    assert depot.trouver_compte(compte.id) is compte


def test_non_connecte(depot: DepotMemoire) -> None:
    """RG2."""
    service = CompteService(depot, SessionDeTest())
    with pytest.raises(NonConnecteError):
        service.lister_mes_comptes()
    with pytest.raises(NonConnecteError):
        service.ouvrir_compte("COURANT")
