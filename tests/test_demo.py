"""Le jeu de démo data/demo.json (A8) est complet et cohérent avec les règles."""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.domaine import TypeTransaction
from kampusbank.persistance import DepotJson
from kampusbank.service.securite import verifier_mot_de_passe
from kampusbank.service.validation import valider_email, valider_telephone

DEMO = Path(__file__).resolve().parent.parent / "data" / "demo.json"


@pytest.fixture(scope="module")
def depot() -> DepotJson:
    return DepotJson(DEMO)


def test_comptages(depot: DepotJson) -> None:
    users = depot.lister_users()
    assert sum(u.admin for u in users) == 1
    assert sum(not u.admin for u in users) == 5
    assert len(depot.lister_comptes()) == 10
    assert len(depot.lister_transactions()) == 30


def test_utilisateurs_valides(depot: DepotJson) -> None:
    for user in depot.lister_users():
        assert valider_email(user.email) == user.email
        assert valider_telephone(user.telephone) == user.telephone
    admin = next(u for u in depot.lister_users() if u.admin)
    assert verifier_mot_de_passe("Admin1234", admin.mot_de_passe_hash)
    client = next(u for u in depot.lister_users() if not u.admin)
    assert verifier_mot_de_passe("Demo1234", client.mot_de_passe_hash)


def test_iban_au_bon_format_et_uniques(depot: DepotJson) -> None:
    ibans = [c.iban for c in depot.lister_comptes()]
    assert all(re.fullmatch(r"FR76-KPBK-(\d{4}-){4}\d{3}", i) for i in ibans)
    assert len(set(ibans)) == len(ibans)


def test_soldes_egaux_a_l_historique(depot: DepotJson) -> None:
    """Rejoue l'historique : chaque solde correspond, et ne passe jamais sous zéro."""
    soldes = {c.id: Decimal("0.00") for c in depot.lister_comptes()}
    for t in depot.lister_transactions():
        assert t.montant > 0
        if t.type is TypeTransaction.DEPOT:
            assert t.montant >= 1  # RG8
            soldes[t.compte_destinataire_id or 0] += t.montant
        elif t.type is TypeTransaction.RETRAIT:
            assert 1 <= t.montant <= 1000  # RG9
            soldes[t.compte_source_id or 0] -= t.montant
        elif t.type is TypeTransaction.VIREMENT_EMIS:
            soldes[t.compte_source_id or 0] -= t.montant
            soldes[t.compte_destinataire_id or 0] += t.montant
        assert all(s >= 0 for s in soldes.values())  # EC3
    assert soldes == {c.id: c.solde for c in depot.lister_comptes()}


def test_chaque_virement_a_ses_deux_transactions(depot: DepotJson) -> None:
    """RG11 : chaque VIREMENT_EMIS est suivi de son VIREMENT_RECU."""
    transactions = depot.lister_transactions()
    for i, t in enumerate(transactions):
        if t.type is TypeTransaction.VIREMENT_EMIS:
            recu = transactions[i + 1]
            assert recu.type is TypeTransaction.VIREMENT_RECU
            assert (recu.compte_source_id, recu.compte_destinataire_id, recu.montant) == (
                t.compte_source_id, t.compte_destinataire_id, t.montant)
