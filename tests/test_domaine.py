"""Tests du domaine : comptes, IBAN, transactions (RG4, RG7, EC2, EC3)."""

from __future__ import annotations

import random
import re
from decimal import Decimal

import pytest

from kampusbank.domaine import (
    PEL,
    CompteBancaire,
    CompteCourant,
    LivretA,
    StatutCompte,
    Transaction,
    TypeTransaction,
    generer_iban,
)
from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    MontantInvalideError,
    SoldeInsuffisantError,
)

from .conftest import HEURE_FIXE

FORMAT_IBAN = re.compile(r"^FR76-KPBK-\d{4}-\d{4}-\d{4}-\d{4}-\d{3}$")


def nouveau_compte(solde: str = "0.00") -> CompteCourant:
    return CompteCourant(1, 1, "FR76-KPBK-0000-0000-0000-0000-001", HEURE_FIXE, Decimal(solde))


# --- EC3 : le solde ne change que par crediter / debiter ----------------------
def test_crediter_augmente_le_solde() -> None:
    compte = nouveau_compte("10.00")
    compte.crediter(Decimal("2.50"))
    assert compte.solde == Decimal("12.50")


def test_debiter_diminue_le_solde() -> None:
    compte = nouveau_compte("10.00")
    compte.debiter(Decimal("10.00"))
    assert compte.solde == Decimal("0.00")


def test_debiter_plus_que_le_solde_est_refuse() -> None:
    compte = nouveau_compte("10.00")
    with pytest.raises(SoldeInsuffisantError):
        compte.debiter(Decimal("10.01"))
    assert compte.solde == Decimal("10.00")


@pytest.mark.parametrize("montant", ["0", "-5.00"])
@pytest.mark.parametrize("operation", ["crediter", "debiter"])
def test_montant_nul_ou_negatif_refuse(operation: str, montant: str) -> None:
    compte = nouveau_compte("10.00")
    with pytest.raises(MontantInvalideError):
        getattr(compte, operation)(Decimal(montant))
    assert compte.solde == Decimal("10.00")


def test_le_solde_ne_peut_pas_etre_modifie_directement() -> None:
    compte = nouveau_compte()
    with pytest.raises(AttributeError):
        compte.solde = Decimal(1000000)  # type: ignore[misc]


def test_decimal_et_pas_float() -> None:
    compte = nouveau_compte()
    compte.crediter(Decimal("0.10"))
    compte.crediter(Decimal("0.20"))
    assert compte.solde == Decimal("0.30")


# --- RG7 : un compte bloqué ne fait aucune transaction ------------------------
@pytest.mark.parametrize("operation", ["crediter", "debiter"])
def test_compte_bloque_ni_debit_ni_credit(operation: str) -> None:
    compte = nouveau_compte("50.00")
    compte.bloquer()
    with pytest.raises(CompteBloqueError):
        getattr(compte, operation)(Decimal("1.00"))
    assert compte.solde == Decimal("50.00")


def test_bloquer_puis_debloquer() -> None:
    compte = nouveau_compte("50.00")
    compte.bloquer()
    assert compte.est_bloque
    compte.debloquer()
    assert compte.statut is StatutCompte.ACTIF
    compte.debiter(Decimal("1.00"))
    assert compte.solde == Decimal("49.00")


# --- RG4 : IBAN ---------------------------------------------------------------
def test_iban_au_bon_format() -> None:
    for _ in range(50):
        assert FORMAT_IBAN.match(generer_iban(lambda iban: False))


def test_iban_unique_on_retire_si_deja_pris() -> None:
    premier = generer_iban(lambda iban: False, random.Random(42))
    deja_pris = {premier}
    second = generer_iban(lambda iban: iban in deja_pris, random.Random(42))
    assert second != premier
    assert FORMAT_IBAN.match(second)


# --- EC2 : hiérarchie de comptes ----------------------------------------------
@pytest.mark.parametrize(
    ("classe", "code", "libelle"),
    [(CompteCourant, "COURANT", "Compte courant"), (LivretA, "LIVRET_A", "Livret A"), (PEL, "PEL", "PEL")],
)
def test_types_de_compte(classe: type[CompteBancaire], code: str, libelle: str) -> None:
    compte = classe(1, 1, "iban", HEURE_FIXE)
    assert isinstance(compte, CompteBancaire)
    assert compte.type == code
    assert compte.libelle_type == libelle
    assert compte.solde == Decimal("0.00")
    assert compte.statut is StatutCompte.ACTIF


# --- Transaction ----------------------------------------------------------------
@pytest.mark.parametrize(
    ("type_transaction", "source", "destinataire", "attendu"),
    [
        (TypeTransaction.DEPOT, None, 2, {2}),
        (TypeTransaction.RETRAIT, 1, None, {1}),
        (TypeTransaction.VIREMENT_EMIS, 1, 2, {1}),
        (TypeTransaction.VIREMENT_RECU, 1, 2, {2}),
        (TypeTransaction.ANNULATION, None, 2, {2}),  # annulation d'un retrait
        (TypeTransaction.ANNULATION, 2, 1, {1, 2}),  # annulation d'un virement
    ],
)
def test_comptes_concernes(
    type_transaction: TypeTransaction,
    source: int | None,
    destinataire: int | None,
    attendu: set[int],
) -> None:
    transaction = Transaction(1, source, destinataire, type_transaction, Decimal("5.00"), HEURE_FIXE)
    assert transaction.comptes_concernes_ids == attendu
