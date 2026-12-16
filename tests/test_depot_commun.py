"""Les MÊMES tests sur tous les dépôts (EC6) : preuve qu'ils sont interchangeables.

DepotMySQL n'est testé que si la variable d'environnement KAMPUSBANK_MYSQL_TEST
vaut "1" (base créée avec persistance/sql/schema.sql, paramètres de kampusbank.toml).
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.domaine import (
    PEL,
    CompteCourant,
    LivretA,
    StatutCompte,
    Transaction,
    TypeTransaction,
    User,
)
from kampusbank.persistance import Depot, DepotJson, DepotMemoire

from .conftest import HEURE_FIXE

RACINE = Path(__file__).resolve().parent.parent


def _depot_mysql() -> Depot:
    if os.environ.get("KAMPUSBANK_MYSQL_TEST") != "1":
        pytest.skip("MySQL non testé (KAMPUSBANK_MYSQL_TEST=1 pour l'activer)")
    from kampusbank.config import charger_config
    from kampusbank.config.config import MySQLConfig
    from kampusbank.persistance.depot_mysql import DepotMySQL

    toml = charger_config(RACINE / "kampusbank.toml")
    mysql = toml.mysql or MySQLConfig("localhost", 3306, "kampusbank", "", "kampusbank")
    depot = DepotMySQL(mysql)
    depot.vider()
    return depot


@pytest.fixture(params=["memoire", "json", "mysql"])
def depot_quelconque(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Depot]:
    if request.param == "memoire":
        yield DepotMemoire()
    elif request.param == "json":
        yield DepotJson(tmp_path / "donnees.json")
    else:
        depot = _depot_mysql()
        yield depot
        depot.vider()  # type: ignore[attr-defined]


def nouvel_user(depot: Depot, email: str = "alice@test.fr", admin: bool = False) -> User:
    user = User(
        id=depot.prochain_id_user(), nom="Dupont", prenom="Alice", email=email,
        telephone="0612345678", adresse="2 rue", date_naissance=date(2000, 5, 17),
        mot_de_passe_hash="$2b$12$hash", admin=admin,
    )
    depot.sauver_user(user)
    return user


def iban(n: int) -> str:
    return f"FR76-KPBK-0000-0000-0000-{n:04d}-000"


# --- Utilisateurs -------------------------------------------------------------
def test_depot_vide(depot_quelconque: Depot) -> None:
    assert depot_quelconque.lister_users() == []
    assert depot_quelconque.lister_comptes() == []
    assert depot_quelconque.lister_transactions() == []
    assert depot_quelconque.prochain_id_user() == 1
    assert depot_quelconque.trouver_user(1) is None
    assert depot_quelconque.trouver_compte(1) is None


def test_user_aller_retour(depot_quelconque: Depot) -> None:
    user = nouvel_user(depot_quelconque, admin=True)
    user.echecs_connexion = 3
    user.bloque_jusqu_a = datetime(2026, 12, 1, 10, 15)
    depot_quelconque.sauver_user(user)

    relu = depot_quelconque.trouver_user(user.id)
    assert relu is not None
    assert (relu.nom, relu.email, relu.date_naissance, relu.admin) == (
        "Dupont", "alice@test.fr", date(2000, 5, 17), True
    )
    assert relu.mot_de_passe_hash == "$2b$12$hash"
    assert relu.echecs_connexion == 3
    assert relu.bloque_jusqu_a == datetime(2026, 12, 1, 10, 15)


def test_ids_croissants(depot_quelconque: Depot) -> None:
    premier = nouvel_user(depot_quelconque)
    second = nouvel_user(depot_quelconque, email="bob@test.fr")
    assert second.id == premier.id + 1


def test_sauver_met_a_jour(depot_quelconque: Depot) -> None:
    user = nouvel_user(depot_quelconque)
    user.nom = "Martin"
    depot_quelconque.sauver_user(user)
    assert len(depot_quelconque.lister_users()) == 1
    relu = depot_quelconque.trouver_user(user.id)
    assert relu is not None and relu.nom == "Martin"


def test_trouver_par_email_sans_casse(depot_quelconque: Depot) -> None:
    user = nouvel_user(depot_quelconque)
    trouve = depot_quelconque.trouver_user_par_email("  ALICE@test.FR ")
    assert trouve is not None and trouve.id == user.id
    assert depot_quelconque.trouver_user_par_email("bob@test.fr") is None


def test_supprimer_user(depot_quelconque: Depot) -> None:
    user = nouvel_user(depot_quelconque)
    depot_quelconque.supprimer_user(user.id)
    assert depot_quelconque.trouver_user(user.id) is None


# --- Comptes ------------------------------------------------------------------
def test_comptes_gardent_leur_type_et_leur_solde(depot_quelconque: Depot) -> None:
    """EC2 : chaque type est recréé avec la bonne classe ; Decimal exact (pas de float)."""
    user = nouvel_user(depot_quelconque)
    classes: list[type[CompteCourant | LivretA | PEL]] = [CompteCourant, LivretA, PEL]
    for i, classe in enumerate(classes, start=1):
        depot_quelconque.sauver_compte(classe(
            depot_quelconque.prochain_id_compte(), user.id, iban(i), HEURE_FIXE,
            solde=Decimal("0.10") + Decimal("0.20"),
            statut=StatutCompte.BLOQUE if classe is PEL else StatutCompte.ACTIF,
        ))
    comptes = depot_quelconque.lister_comptes_de(user.id)
    assert [type(c) for c in comptes] == [CompteCourant, LivretA, PEL]
    assert all(c.solde == Decimal("0.30") for c in comptes)
    assert comptes[2].est_bloque and not comptes[0].est_bloque
    assert comptes[0].date_creation == HEURE_FIXE


def test_trouver_compte_par_iban_et_supprimer(depot_quelconque: Depot) -> None:
    user = nouvel_user(depot_quelconque)
    compte = CompteCourant(depot_quelconque.prochain_id_compte(), user.id, iban(1), HEURE_FIXE)
    depot_quelconque.sauver_compte(compte)
    trouve = depot_quelconque.trouver_compte_par_iban(iban(1))
    assert trouve is not None and trouve.id == compte.id
    assert depot_quelconque.trouver_compte_par_iban(iban(2)) is None
    depot_quelconque.supprimer_compte(compte.id)
    assert depot_quelconque.lister_comptes() == []


def test_lister_comptes_de_filtre_par_proprietaire(depot_quelconque: Depot) -> None:
    alice = nouvel_user(depot_quelconque)
    bob = nouvel_user(depot_quelconque, email="bob@test.fr")
    depot_quelconque.sauver_compte(CompteCourant(1, alice.id, iban(1), HEURE_FIXE))
    depot_quelconque.sauver_compte(CompteCourant(2, bob.id, iban(2), HEURE_FIXE))
    assert [c.id for c in depot_quelconque.lister_comptes_de(bob.id)] == [2]


# --- Transactions et atomicité ------------------------------------------------
def test_operation_virement(depot_quelconque: Depot) -> None:
    """RG11 : comptes et transactions du virement enregistrés ensemble."""
    user = nouvel_user(depot_quelconque)
    a = CompteCourant(1, user.id, iban(1), HEURE_FIXE, solde=Decimal("100.00"))
    b = LivretA(2, user.id, iban(2), HEURE_FIXE)
    depot_quelconque.sauver_compte(a)
    depot_quelconque.sauver_compte(b)

    a2 = CompteCourant(1, user.id, iban(1), HEURE_FIXE, solde=Decimal("70.00"))
    b2 = LivretA(2, user.id, iban(2), HEURE_FIXE, solde=Decimal("30.00"))
    depot_quelconque.enregistrer_operation([a2, b2], [
        Transaction(1, 1, 2, TypeTransaction.VIREMENT_EMIS, Decimal("30.00"), HEURE_FIXE, "loyer"),
        Transaction(2, 1, 2, TypeTransaction.VIREMENT_RECU, Decimal("30.00"), HEURE_FIXE, "loyer"),
    ])

    relu_a = depot_quelconque.trouver_compte(1)
    relu_b = depot_quelconque.trouver_compte(2)
    assert relu_a is not None and relu_a.solde == Decimal("70.00")
    assert relu_b is not None and relu_b.solde == Decimal("30.00")
    assert [t.type for t in depot_quelconque.lister_transactions_de(2)] == [
        TypeTransaction.VIREMENT_EMIS, TypeTransaction.VIREMENT_RECU,
    ]
    assert depot_quelconque.prochain_id_transaction() == 3


def test_transactions_aller_retour_et_filtre(depot_quelconque: Depot) -> None:
    depot_quelconque.ajouter_transaction(
        Transaction(1, None, 5, TypeTransaction.DEPOT, Decimal("12.50"), HEURE_FIXE, "dépôt")
    )
    depot_quelconque.ajouter_transaction(
        Transaction(2, 6, None, TypeTransaction.RETRAIT, Decimal("1.00"), HEURE_FIXE)
    )
    assert depot_quelconque.lister_transactions_de(5) == [
        Transaction(1, None, 5, TypeTransaction.DEPOT, Decimal("12.50"), HEURE_FIXE, "dépôt")
    ]
    assert [t.id for t in depot_quelconque.lister_transactions()] == [1, 2]
    assert depot_quelconque.lister_transactions_de(99) == []
