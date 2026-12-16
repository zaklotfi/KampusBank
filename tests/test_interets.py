"""Intérêts annuels (polymorphisme EC2, configuration EC7) et statistiques des dépôts."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from kampusbank.config import charger_config
from kampusbank.domaine import PEL, CompteCourant, LivretA, TypeTransaction, User
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    ConfigurationError,
    InteretsDejaVersesError,
    MontantInvalideError,
)
from kampusbank.persistance import DepotMemoire
from kampusbank.service import AdminService, Session

from .conftest import HEURE_FIXE
from .test_admin import ajouter_compte, ajouter_transaction, ajouter_user

TAUX = {"LIVRET_A": Decimal("0.024"), "PEL": Decimal("0.0175")}


@pytest.fixture
def service(depot: DepotMemoire, session: Session) -> AdminService:
    admin = ajouter_user(depot, "Admin", "Chef", "admin@test.fr", admin=True)
    session.ouvrir(admin)
    return AdminService(depot, session, horloge=lambda: HEURE_FIXE, taux_interets=TAUX)


@pytest.fixture
def yasmine(depot: DepotMemoire) -> User:
    return ajouter_user(depot, "Benali", "Yasmine", "yasmine@test.fr")


# --- Domaine : chaque compte calcule ses intérêts (EC2) -------------------------
def test_livret_a_remunere_et_arrondi_au_centime() -> None:
    livret = LivretA(1, 1, "FR76", HEURE_FIXE, solde=Decimal("1234.56"))
    assert livret.calculer_interets(Decimal("0.024")) == Decimal("29.63")  # 29,629 arrondi


def test_pel_remunere() -> None:
    pel = PEL(1, 1, "FR76", HEURE_FIXE, solde=Decimal("10000.00"))
    assert pel.calculer_interets(Decimal("0.0175")) == Decimal("175.00")


def test_compte_courant_jamais_remunere() -> None:
    courant = CompteCourant(1, 1, "FR76", HEURE_FIXE, solde=Decimal("5000.00"))
    assert courant.calculer_interets(Decimal("0.10")) == Decimal("0.00")


def test_taux_negatif_refuse() -> None:
    with pytest.raises(MontantInvalideError):
        LivretA(1, 1, "FR76", HEURE_FIXE, solde=Decimal("100.00")).calculer_interets(
            Decimal("-0.01")
        )


# --- Service ----------------------------------------------------------------------
def test_verser_interets(service: AdminService, depot: DepotMemoire, yasmine: User) -> None:
    courant = ajouter_compte(depot, yasmine, solde="500.00")
    livret = ajouter_compte(depot, yasmine, solde="1000.00", classe=LivretA)

    versements = service.verser_interets()

    assert [v.compte_destinataire_id for v in versements] == [livret.id]
    versement = versements[0]
    assert versement.type is TypeTransaction.INTERETS
    assert versement.montant == Decimal("24.00")
    assert versement.compte_source_id is None
    assert versement.libelle == "Intérêts 2026 (2,4 %)"
    assert depot.trouver_compte(livret.id).solde == Decimal("1024.00")  # type: ignore[union-attr]
    assert depot.trouver_compte(courant.id).solde == Decimal("500.00")  # type: ignore[union-attr]
    assert versement in depot.lister_transactions_de(livret.id)  # RG12


def test_verser_interets_ignore_les_comptes_bloques(
    service: AdminService, depot: DepotMemoire, yasmine: User
) -> None:
    livret = ajouter_compte(depot, yasmine, solde="1000.00", classe=LivretA)
    livret.bloquer()
    depot.sauver_compte(livret)
    assert service.verser_interets() == []
    assert depot.trouver_compte(livret.id).solde == Decimal("1000.00")  # type: ignore[union-attr]


def test_verser_interets_une_seule_fois_par_an(
    service: AdminService, depot: DepotMemoire, yasmine: User
) -> None:
    ajouter_compte(depot, yasmine, solde="1000.00", classe=LivretA)
    service.verser_interets()
    with pytest.raises(InteretsDejaVersesError):
        service.verser_interets()


def test_verser_interets_l_annee_suivante(
    depot: DepotMemoire, session: Session, service: AdminService, yasmine: User
) -> None:
    livret = ajouter_compte(depot, yasmine, solde="1000.00", classe=LivretA)
    service.verser_interets()
    an_prochain = AdminService(
        depot, session, horloge=lambda: datetime(2027, 12, 31), taux_interets=TAUX
    )
    an_prochain.verser_interets()
    assert depot.trouver_compte(livret.id).solde == Decimal("1048.58")  # type: ignore[union-attr]


def test_verser_interets_reserve_a_l_admin(depot: DepotMemoire, session: Session, yasmine: User) -> None:
    session.ouvrir(yasmine)
    with pytest.raises(AccesRefuseError):
        AdminService(depot, session, taux_interets=TAUX).verser_interets()


def test_type_sans_taux_non_remunere(depot: DepotMemoire, session: Session, yasmine: User) -> None:
    admin = ajouter_user(depot, "Admin", "Chef", "admin@test.fr", admin=True)
    session.ouvrir(admin)
    ajouter_compte(depot, yasmine, solde="1000.00", classe=LivretA)
    assert AdminService(depot, session, horloge=lambda: HEURE_FIXE).verser_interets() == []


# --- Statistiques : somme des soldes et dépôts effectués --------------------------
def test_statistiques_depots_effectues(
    service: AdminService, depot: DepotMemoire, yasmine: User
) -> None:
    compte = ajouter_compte(depot, yasmine, solde="150.00")
    ajouter_transaction(depot, TypeTransaction.DEPOT, "100.00", None, compte.id)
    ajouter_transaction(depot, TypeTransaction.DEPOT, "80.00", None, compte.id)
    ajouter_transaction(depot, TypeTransaction.RETRAIT, "30.00", compte.id, None)
    stats = service.statistiques()
    assert stats.total_depots == Decimal("150.00")  # soldes
    assert stats.montant_depose == Decimal("180.00")  # opérations de dépôt


def test_statistiques_sans_les_depots_annules(
    service: AdminService, depot: DepotMemoire, yasmine: User
) -> None:
    compte = ajouter_compte(depot, yasmine)
    ajouter_transaction(depot, TypeTransaction.DEPOT, "100.00", None, compte.id)
    ajouter_transaction(depot, TypeTransaction.DEPOT, "40.00", None, compte.id)
    compte.crediter(Decimal("140.00"))
    depot.sauver_compte(compte)
    service.annuler_derniere_operation(compte.id)  # annule le dépôt de 40 €
    assert service.statistiques().montant_depose == Decimal("100.00")


def test_annulation_d_un_retrait_ne_touche_pas_les_depots(
    service: AdminService, depot: DepotMemoire, yasmine: User
) -> None:
    compte = ajouter_compte(depot, yasmine, solde="70.00")
    ajouter_transaction(depot, TypeTransaction.DEPOT, "100.00", None, compte.id)
    ajouter_transaction(depot, TypeTransaction.RETRAIT, "30.00", compte.id, None)
    service.annuler_derniere_operation(compte.id)
    assert service.statistiques().montant_depose == Decimal("100.00")


# --- Configuration (EC7) ---------------------------------------------------------------
def _toml(tmp_path: Path, interets: str) -> Path:
    chemin = tmp_path / "kampusbank.toml"
    base = (Path(__file__).parent.parent / "kampusbank.toml").read_text(encoding="utf-8")
    debut = base.index("[interets]")
    fin = base.index("[admin_initial]")
    chemin.write_text(base[:debut] + interets + "\n" + base[fin:], encoding="utf-8")
    return chemin


def test_config_lit_les_taux_en_pourcentage(tmp_path: Path) -> None:
    config = charger_config(_toml(tmp_path, '[interets]\nLIVRET_A = 2.4\nPEL = "1.75"\n'))
    assert config.taux_interets == {"LIVRET_A": Decimal("0.024"), "PEL": Decimal("0.0175")}


def test_config_sans_section_interets(tmp_path: Path) -> None:
    assert charger_config(_toml(tmp_path, "")).taux_interets == {}


@pytest.mark.parametrize("valeur", ["-1", "101", '"abc"', "true"])
def test_config_taux_invalide(tmp_path: Path, valeur: str) -> None:
    with pytest.raises(ConfigurationError):
        charger_config(_toml(tmp_path, f"[interets]\nLIVRET_A = {valeur}\n"))
