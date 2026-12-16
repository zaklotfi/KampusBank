"""Tests de OperationService (RG7 à RG12, RG17)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest

from kampusbank.domaine import (
    CompteBancaire,
    CompteCourant,
    LivretA,
    Transaction,
    TypeTransaction,
    User,
)
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    CompteBloqueError,
    CompteIntrouvableError,
    MontantInvalideError,
    NonConnecteError,
    PlafondDepasseError,
    SoldeInsuffisantError,
    VirementInvalideError,
)
from kampusbank.persistance import DepotMemoire
from kampusbank.service import OperationService

from .conftest import HEURE_FIXE, HorlogeTest, SessionDeTest

IBAN_BOB = "FR76-KPBK-2222-2222-2222-2222-222"


@pytest.fixture
def service(
    depot: DepotMemoire,
    session_client: SessionDeTest,
    horloge: HorlogeTest,
    validation_provisoire: None,
) -> OperationService:
    return OperationService(depot, session_client, horloge)


@pytest.fixture
def courant(depot: DepotMemoire, client: User) -> CompteCourant:
    """Compte courant d'Alice avec 2 000 €."""
    compte = CompteCourant(1, client.id, "FR76-KPBK-1111-1111-1111-1111-111", HEURE_FIXE, Decimal("2000.00"))
    depot.sauver_compte(compte)
    return compte


@pytest.fixture
def livret(depot: DepotMemoire, client: User) -> LivretA:
    """Livret A d'Alice, vide."""
    compte = LivretA(2, client.id, "FR76-KPBK-1111-1111-1111-1111-222", HEURE_FIXE)
    depot.sauver_compte(compte)
    return compte


@pytest.fixture
def compte_bob(depot: DepotMemoire, autre_client: User) -> CompteCourant:
    """Compte de Bob, un autre client."""
    compte = CompteCourant(3, autre_client.id, IBAN_BOB, HEURE_FIXE, Decimal("100.00"))
    depot.sauver_compte(compte)
    return compte


def soldes(*comptes: CompteBancaire) -> list[Decimal]:
    return [c.solde for c in comptes]


# --- RG8 : dépôt ------------------------------------------------------------
def test_depot(service: OperationService, livret: LivretA, depot: DepotMemoire) -> None:
    transaction = service.deposer(livret.id, Decimal("50.00"), "cadeau")
    assert livret.solde == Decimal("50.00")
    assert transaction.type is TypeTransaction.DEPOT
    assert transaction.compte_source_id is None
    assert transaction.compte_destinataire_id == livret.id
    assert transaction.libelle == "cadeau"
    assert transaction.date == HEURE_FIXE
    assert depot.lister_transactions() == [transaction]  # RG12


@pytest.mark.parametrize(("montant", "accepte"), [("0.99", False), ("1.00", True), ("50000.00", True)])
def test_depot_minimum(service: OperationService, livret: LivretA, montant: str, accepte: bool) -> None:
    if accepte:
        service.deposer(livret.id, Decimal(montant))
        assert livret.solde == Decimal(montant)
    else:
        with pytest.raises(PlafondDepasseError):
            service.deposer(livret.id, Decimal(montant))
        assert livret.solde == Decimal("0.00")


# --- RG9 : retrait ----------------------------------------------------------
@pytest.mark.parametrize(
    ("montant", "accepte"),
    [("0.99", False), ("1.00", True), ("1000.00", True), ("1000.01", False)],
)
def test_retrait_bornes(service: OperationService, courant: CompteCourant, montant: str, accepte: bool) -> None:
    if accepte:
        service.retirer(courant.id, Decimal(montant))
        assert courant.solde == Decimal("2000.00") - Decimal(montant)
    else:
        with pytest.raises(PlafondDepasseError):
            service.retirer(courant.id, Decimal(montant))
        assert courant.solde == Decimal("2000.00")


def test_retrait_solde_jamais_negatif(
    service: OperationService, livret: LivretA, depot: DepotMemoire
) -> None:
    service.deposer(livret.id, Decimal("20.00"))
    with pytest.raises(SoldeInsuffisantError):
        service.retirer(livret.id, Decimal("20.01"))
    assert livret.solde == Decimal("20.00")
    assert len(depot.lister_transactions()) == 1  # le retrait raté n'est pas historisé


# --- RG17 : montants ----------------------------------------------------------
@pytest.mark.parametrize("montant", ["10.001", "-5", "0"])
def test_montant_invalide(service: OperationService, courant: CompteCourant, montant: str) -> None:
    with pytest.raises(MontantInvalideError):
        service.deposer(courant.id, Decimal(montant))


# --- RG7 : compte bloqué ------------------------------------------------------
def test_compte_bloque_aucune_operation(service: OperationService, courant: CompteCourant) -> None:
    courant.bloquer()
    with pytest.raises(CompteBloqueError):
        service.deposer(courant.id, Decimal("10.00"))
    with pytest.raises(CompteBloqueError):
        service.retirer(courant.id, Decimal("10.00"))
    assert courant.solde == Decimal("2000.00")


# --- RG10 et RG11 : virements -------------------------------------------------
def test_virement_entre_mes_comptes(
    service: OperationService, courant: CompteCourant, livret: LivretA, depot: DepotMemoire
) -> None:
    emis, recu = service.virer(courant.id, livret.id, Decimal("300.00"), "épargne")
    assert soldes(courant, livret) == [Decimal("1700.00"), Decimal("300.00")]
    assert emis.type is TypeTransaction.VIREMENT_EMIS
    assert recu.type is TypeTransaction.VIREMENT_RECU
    for t in (emis, recu):
        assert (t.compte_source_id, t.compte_destinataire_id) == (courant.id, livret.id)
        assert t.montant == Decimal("300.00")
    assert emis.id != recu.id
    assert depot.lister_transactions() == [emis, recu]


def test_virement_par_iban_vers_un_autre_client(
    service: OperationService, courant: CompteCourant, compte_bob: CompteCourant
) -> None:
    service.virer_par_iban(courant.id, f"  {IBAN_BOB} ", Decimal("25.50"))
    assert soldes(courant, compte_bob) == [Decimal("1974.50"), Decimal("125.50")]


def test_virement_solde_insuffisant_rien_ne_bouge(
    service: OperationService, courant: CompteCourant, livret: LivretA, depot: DepotMemoire
) -> None:
    with pytest.raises(SoldeInsuffisantError):
        service.virer(livret.id, courant.id, Decimal("1.00"))
    assert soldes(courant, livret) == [Decimal("2000.00"), Decimal("0.00")]
    assert depot.lister_transactions() == []


def test_virement_vers_compte_bloque_atomique(
    service: OperationService, courant: CompteCourant, compte_bob: CompteCourant, depot: DepotMemoire
) -> None:
    """RG11 : le débit n'a pas lieu si le crédit est impossible."""
    compte_bob.bloquer()
    with pytest.raises(CompteBloqueError):
        service.virer_par_iban(courant.id, IBAN_BOB, Decimal("100.00"))
    assert soldes(courant, compte_bob) == [Decimal("2000.00"), Decimal("100.00")]
    assert depot.lister_transactions() == []


def test_virement_depuis_compte_bloque(
    service: OperationService, courant: CompteCourant, livret: LivretA
) -> None:
    courant.bloquer()
    with pytest.raises(CompteBloqueError):
        service.virer(courant.id, livret.id, Decimal("10.00"))
    assert soldes(courant, livret) == [Decimal("2000.00"), Decimal("0.00")]


def test_virement_vers_le_meme_compte(service: OperationService, courant: CompteCourant) -> None:
    with pytest.raises(VirementInvalideError):
        service.virer(courant.id, courant.id, Decimal("10.00"))


def test_virement_minimum(service: OperationService, courant: CompteCourant, livret: LivretA) -> None:
    with pytest.raises(PlafondDepasseError):
        service.virer(courant.id, livret.id, Decimal("0.99"))


def test_virement_iban_inconnu(service: OperationService, courant: CompteCourant) -> None:
    with pytest.raises(CompteIntrouvableError):
        service.virer_par_iban(courant.id, "FR76-KPBK-0000-0000-0000-0000-000", Decimal("10.00"))


def test_virer_par_id_vers_le_compte_d_un_autre_refuse(
    service: OperationService, courant: CompteCourant, compte_bob: CompteCourant
) -> None:
    """virer() est réservé à ses propres comptes ; vers un autre client, c'est par IBAN."""
    with pytest.raises(AccesRefuseError):
        service.virer(courant.id, compte_bob.id, Decimal("10.00"))


# --- RG2 : accès ------------------------------------------------------------
def test_operation_sur_le_compte_d_un_autre(service: OperationService, compte_bob: CompteCourant) -> None:
    with pytest.raises(AccesRefuseError):
        service.retirer(compte_bob.id, Decimal("10.00"))
    assert compte_bob.solde == Decimal("100.00")


@pytest.mark.usefixtures("validation_provisoire")
def test_operation_sans_etre_connecte(depot: DepotMemoire, courant: CompteCourant) -> None:
    service = OperationService(depot, SessionDeTest())
    with pytest.raises(NonConnecteError):
        service.deposer(courant.id, Decimal("10.00"))


# --- RG12 : historique filtrable -----------------------------------------------
@pytest.fixture
def operations(
    service: OperationService,
    horloge: HorlogeTest,
    courant: CompteCourant,
    livret: LivretA,
    compte_bob: CompteCourant,
) -> None:
    """1er déc : dépôt 100 sur courant. 2 déc : retrait 50. 3 déc : virement 200 vers livret.
    4 déc : virement 10 vers Bob."""
    service.deposer(courant.id, Decimal("100.00"))
    horloge.avancer(days=1)
    service.retirer(courant.id, Decimal("50.00"))
    horloge.avancer(days=1)
    service.virer(courant.id, livret.id, Decimal("200.00"))
    horloge.avancer(days=1)
    service.virer_par_iban(courant.id, IBAN_BOB, Decimal("10.00"))


@pytest.mark.usefixtures("operations")
def test_historique_complet(service: OperationService) -> None:
    types = [t.type for t in service.historique()]
    assert types == [
        TypeTransaction.DEPOT,
        TypeTransaction.RETRAIT,
        TypeTransaction.VIREMENT_EMIS,
        TypeTransaction.VIREMENT_RECU,
        TypeTransaction.VIREMENT_EMIS,  # le RECU de Bob n'apparaît pas chez Alice
    ]


@pytest.mark.usefixtures("operations")
def test_historique_par_compte(service: OperationService, livret: LivretA) -> None:
    lignes = service.historique(compte_id=livret.id)
    assert [(t.type, t.montant) for t in lignes] == [(TypeTransaction.VIREMENT_RECU, Decimal("200.00"))]


@pytest.mark.usefixtures("operations")
def test_historique_par_type(service: OperationService) -> None:
    lignes = service.historique(type=TypeTransaction.VIREMENT_EMIS)
    assert [t.montant for t in lignes] == [Decimal("200.00"), Decimal("10.00")]


@pytest.mark.usefixtures("operations")
def test_historique_par_periode(service: OperationService) -> None:
    lignes = service.historique(debut=datetime(2026, 12, 2), fin=datetime(2026, 12, 3, 23, 59))
    assert [t.type for t in lignes] == [
        TypeTransaction.RETRAIT,
        TypeTransaction.VIREMENT_EMIS,
        TypeTransaction.VIREMENT_RECU,
    ]


@pytest.mark.usefixtures("operations")
def test_historique_d_un_compte_d_un_autre(service: OperationService, compte_bob: CompteCourant) -> None:
    with pytest.raises(AccesRefuseError):
        service.historique(compte_id=compte_bob.id)


@pytest.mark.usefixtures("operations")
def test_annulation_d_un_virement_visible_sur_les_deux_comptes(
    service: OperationService, depot: DepotMemoire, courant: CompteCourant, livret: LivretA
) -> None:
    """RG13 + RG12 : l'annulation d'un virement (une seule transaction, faite par
    l'admin) apparaît dans l'historique des deux comptes touchés."""
    annulation = Transaction(
        depot.prochain_id_transaction(),
        livret.id,
        courant.id,
        TypeTransaction.ANNULATION,
        Decimal("200.00"),
        datetime(2026, 12, 5),
    )
    depot.ajouter_transaction(annulation)
    assert service.historique(compte_id=livret.id)[-1] == annulation
    assert service.historique(compte_id=courant.id)[-1] == annulation
    assert service.historique().count(annulation) == 1
