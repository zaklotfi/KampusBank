"""Tests du socle commun (étape 0). Ils doivent rester verts pendant tout le projet."""

from __future__ import annotations

import ast
import dataclasses
from decimal import Decimal
from pathlib import Path

import pytest

import kampusbank
from kampusbank.domaine import (
    PEL,
    TYPES_COMPTE,
    CompteBancaire,
    CompteCourant,
    LivretA,
    Transaction,
    TypeTransaction,
    User,
    creer_compte,
    exceptions,
)
from kampusbank.domaine.exceptions import KampusBankError, TypeCompteInconnuError
from kampusbank.persistance import DepotMemoire

from .conftest import HEURE_FIXE


def test_toutes_les_exceptions_derivent_de_kampusbankerror() -> None:
    classes = [
        obj
        for obj in vars(exceptions).values()
        if isinstance(obj, type) and issubclass(obj, Exception)
    ]
    assert len(classes) > 10
    assert all(issubclass(c, KampusBankError) for c in classes)


def test_compte_bancaire_est_abstrait() -> None:
    with pytest.raises(TypeError):
        CompteBancaire(1, 1, "iban", HEURE_FIXE)  # type: ignore[abstract]


def test_registre_des_types_de_compte() -> None:
    assert TYPES_COMPTE == {"COURANT": CompteCourant, "LIVRET_A": LivretA, "PEL": PEL}


def test_creer_compte_par_code() -> None:
    compte = creer_compte("LIVRET_A", 1, 1, "FR76-KPBK-0000-0000-0000-0000-001", HEURE_FIXE)
    assert isinstance(compte, LivretA)
    assert compte.solde == Decimal("0.00")
    assert compte.type == "LIVRET_A"


def test_creer_compte_type_inconnu() -> None:
    with pytest.raises(TypeCompteInconnuError):
        creer_compte("ASSURANCE_VIE", 1, 1, "x", HEURE_FIXE)


def test_transaction_immuable() -> None:
    t = Transaction(1, None, 1, TypeTransaction.DEPOT, Decimal("10.00"), HEURE_FIXE)
    with pytest.raises(dataclasses.FrozenInstanceError):
        t.montant = Decimal("99.00")  # type: ignore[misc]


def test_depot_memoire(depot: DepotMemoire, client: User, compte_courant: CompteCourant) -> None:
    assert depot.trouver_user_par_email("ALICE@test.fr") is client
    assert depot.lister_comptes_de(client.id) == [compte_courant]
    assert depot.trouver_compte_par_iban(compte_courant.iban) is compte_courant
    assert depot.prochain_id_user() == 2


def test_domaine_n_importe_ni_tkinter_ni_json() -> None:
    """EC1."""
    dossier = Path(kampusbank.__file__).parent / "domaine"
    interdits = {"tkinter", "json"}
    for fichier in dossier.glob("*.py"):
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Import):
                noms = {a.name.split(".")[0] for a in noeud.names}
            elif isinstance(noeud, ast.ImportFrom):
                noms = {(noeud.module or "").split(".")[0]}
            else:
                continue
            assert not noms & interdits, f"{fichier.name} importe {noms & interdits}"
