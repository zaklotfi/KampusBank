"""Tests propres au DepotJson (A6) : format du fichier, relecture, atomicité (RG11)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.domaine import CompteCourant, Transaction, TypeTransaction, User
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.persistance import DepotJson

from .conftest import HEURE_FIXE


@pytest.fixture
def fichier(tmp_path: Path) -> Path:
    return tmp_path / "sous-dossier" / "donnees.json"


def remplir(depot: DepotJson) -> None:
    depot.sauver_user(User(1, "Dupont", "Alice", "alice@test.fr", "0612345678", "2 rue",
                           date(2000, 5, 17), "$2b$12$hash"))
    depot.sauver_compte(CompteCourant(1, 1, "FR76-KPBK-0000-0000-0000-0001-000", HEURE_FIXE,
                                      solde=Decimal("12.50")))
    depot.ajouter_transaction(
        Transaction(1, None, 1, TypeTransaction.DEPOT, Decimal("12.50"), HEURE_FIXE)
    )


def test_fichier_absent_donne_un_depot_vide(fichier: Path) -> None:
    depot = DepotJson(fichier)
    assert depot.lister_users() == []
    assert not fichier.exists()  # rien n'est écrit tant qu'on ne sauve rien


def test_donnees_relues_apres_redemarrage(fichier: Path) -> None:
    remplir(DepotJson(fichier))
    relu = DepotJson(fichier)
    compte = relu.trouver_compte(1)
    assert compte is not None and compte.solde == Decimal("12.50")
    assert relu.lister_transactions()[0].date == HEURE_FIXE
    assert relu.trouver_user_par_email("alice@test.fr") is not None


def test_format_du_fichier(fichier: Path) -> None:
    """Decimal en texte (jamais de float), dates en ISO 8601, accents lisibles."""
    remplir(DepotJson(fichier))
    texte = fichier.read_text(encoding="utf-8")
    donnees = json.loads(texte)
    assert donnees["comptes"][0]["solde"] == "12.50"
    assert donnees["transactions"][0]["montant"] == "12.50"
    assert donnees["comptes"][0]["date_creation"] == "2026-12-01T10:00:00"
    assert donnees["users"][0]["date_naissance"] == "2000-05-17"
    assert donnees["comptes"][0]["type"] == "COURANT"


def test_aucun_fichier_temporaire_ne_reste(fichier: Path) -> None:
    remplir(DepotJson(fichier))
    assert [p.name for p in fichier.parent.iterdir()] == ["donnees.json"]


def test_rg11_echec_d_ecriture_ne_change_rien(
    fichier: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si l'écriture échoue au milieu, ni le fichier ni la mémoire ne changent."""
    depot = DepotJson(fichier)
    remplir(depot)
    avant = fichier.read_bytes()

    def panne(*_: object) -> None:
        raise OSError("disque plein")

    monkeypatch.setattr("kampusbank.persistance.depot_json.os.replace", panne)
    compte = CompteCourant(1, 1, "FR76-KPBK-0000-0000-0000-0001-000", HEURE_FIXE,
                           solde=Decimal("2.50"))
    with pytest.raises(PersistanceError):
        depot.enregistrer_operation([compte], [
            Transaction(2, 1, None, TypeTransaction.RETRAIT, Decimal("10.00"), HEURE_FIXE)
        ])

    assert fichier.read_bytes() == avant
    relu = depot.trouver_compte(1)
    assert relu is not None and relu.solde == Decimal("12.50")
    assert len(depot.lister_transactions()) == 1
    assert [p.name for p in fichier.parent.iterdir()] == ["donnees.json"]


@pytest.mark.parametrize("contenu", ["{pas du json", "[]", '{"users": []}'])
def test_fichier_corrompu(fichier: Path, contenu: str) -> None:
    fichier.parent.mkdir(parents=True)
    fichier.write_text(contenu, encoding="utf-8")
    with pytest.raises(PersistanceError):
        DepotJson(fichier)
