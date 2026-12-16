"""Tests du bloc D1 : AdminService (RG2, RG13, recherche, statistiques).

Les tests qui ont besoin de crediter / debiter / bloquer (tâche Z1 de Zakaria)
sont sautés tant que Z1 n'est pas dans main ; ils s'activent tout seuls ensuite.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from kampusbank.domaine import (
    CompteCourant,
    LivretA,
    Transaction,
    TypeTransaction,
    User,
)
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AucuneOperationAAnnulerError,
    CompteBloqueError,
    CompteIntrouvableError,
    EmailDejaUtiliseError,
    NonConnecteError,
    SoldeInsuffisantError,
    TelephoneInvalideError,
    UtilisateurIntrouvableError,
)
from kampusbank.persistance import DepotMemoire
from kampusbank.service import AdminService, Session

from .conftest import HEURE_FIXE


def _z1_disponible() -> bool:
    try:
        CompteCourant(0, 0, "x", HEURE_FIXE).crediter(Decimal("1.00"))
    except NotImplementedError:
        return False
    return True


exige_z1 = pytest.mark.skipif(
    not _z1_disponible(), reason="attend crediter/debiter/bloquer (tâche Z1 de Zakaria)"
)


# --- Données de test ----------------------------------------------------------
def ajouter_user(depot: DepotMemoire, nom: str, prenom: str, email: str, admin: bool = False) -> User:
    user = User(depot.prochain_id_user(), nom, prenom, email, "0612345678", "1 rue",
                date(2000, 1, 1), "hash", admin=admin)
    depot.sauver_user(user)
    return user


def ajouter_compte(depot: DepotMemoire, user: User, solde: str = "0.00",
                   classe: type[CompteCourant | LivretA] = CompteCourant) -> CompteCourant | LivretA:
    numero = depot.prochain_id_compte()
    compte = classe(numero, user.id, f"FR76-KPBK-1111-2222-3333-{numero:04d}-000", HEURE_FIXE,
                    solde=Decimal(solde))
    depot.sauver_compte(compte)
    return compte


def ajouter_transaction(depot: DepotMemoire, type_: TypeTransaction, montant: str,
                        source: int | None, destinataire: int | None) -> Transaction:
    t = Transaction(depot.prochain_id_transaction(), source, destinataire, type_,
                    Decimal(montant), HEURE_FIXE)
    depot.ajouter_transaction(t)
    return t


@pytest.fixture
def admin(depot: DepotMemoire) -> User:
    return ajouter_user(depot, "Admin", "Chef", "admin@test.fr", admin=True)


@pytest.fixture
def service(depot: DepotMemoire, session: Session, admin: User) -> AdminService:
    session.ouvrir(admin)
    return AdminService(depot, session, horloge=lambda: HEURE_FIXE)


# --- RG2 : réservé aux administrateurs ----------------------------------------
APPELS = [
    ("lister_clients", ()), ("detail_client", (1,)), ("modifier_client", (1,)),
    ("supprimer_client", (1,)), ("rechercher_clients", ()), ("lister_comptes", ()),
    ("comptes_du_client", (1,)), ("bloquer_compte", (1,)), ("debloquer_compte", (1,)),
    ("historique_compte", (1,)), ("annuler_derniere_operation", (1,)), ("statistiques", ()),
]


@pytest.mark.parametrize(("methode", "arguments"), APPELS, ids=[a[0] for a in APPELS])
def test_rg2_refuse_sans_connexion(
    depot: DepotMemoire, session: Session, methode: str, arguments: tuple[int, ...]
) -> None:
    with pytest.raises(NonConnecteError):
        getattr(AdminService(depot, session), methode)(*arguments)


@pytest.mark.parametrize(("methode", "arguments"), APPELS, ids=[a[0] for a in APPELS])
def test_rg2_refuse_a_un_client(
    depot: DepotMemoire, session: Session, client: User, methode: str, arguments: tuple[int, ...]
) -> None:
    session.ouvrir(client)
    with pytest.raises(AccesRefuseError):
        getattr(AdminService(depot, session), methode)(*arguments)


# --- Clients ------------------------------------------------------------------
def test_lister_clients_sans_admin_et_trie(service: AdminService, depot: DepotMemoire) -> None:
    ajouter_user(depot, "Zola", "Emile", "emile@test.fr")
    ajouter_user(depot, "Curie", "Marie", "marie@test.fr")
    assert [c.nom for c in service.lister_clients()] == ["Curie", "Zola"]


def test_detail_client(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client)
    user, comptes = service.detail_client(client.id)
    assert user is client
    assert comptes == [compte]


def test_detail_client_introuvable_ou_admin(service: AdminService, admin: User) -> None:
    with pytest.raises(UtilisateurIntrouvableError):
        service.detail_client(999)
    with pytest.raises(UtilisateurIntrouvableError):
        service.detail_client(admin.id)  # un admin n'est pas un client


def test_modifier_client(service: AdminService, client: User) -> None:
    service.modifier_client(client.id, nom=" Martin ", email="Alice.M@Test.fr",
                            telephone="07 00 00 00 00")
    assert (client.nom, client.email, client.telephone) == ("Martin", "alice.m@test.fr",
                                                            "0700000000")
    assert client.prenom == "Alice"


def test_modifier_client_validation_rien_ne_change(service: AdminService, client: User) -> None:
    with pytest.raises(TelephoneInvalideError):
        service.modifier_client(client.id, nom="Martin", telephone="12")
    assert client.nom == "Dupont"


def test_modifier_client_email_pris(service: AdminService, client: User) -> None:
    with pytest.raises(EmailDejaUtiliseError):
        service.modifier_client(client.id, email="admin@test.fr")


def test_supprimer_client_et_ses_comptes(
    service: AdminService, depot: DepotMemoire, client: User
) -> None:
    autre = ajouter_user(depot, "Autre", "Bob", "bob@test.fr")
    ajouter_compte(depot, client)
    ajouter_compte(depot, client)
    compte_autre = ajouter_compte(depot, autre)
    service.supprimer_client(client.id)
    assert depot.trouver_user(client.id) is None
    assert depot.lister_comptes() == [compte_autre]


# --- Recherche combinée -------------------------------------------------------
@pytest.fixture
def annuaire(depot: DepotMemoire) -> dict[str, User]:
    alice = ajouter_user(depot, "Dupont", "Alice", "alice@gmail.com")
    bob = ajouter_user(depot, "Dupont", "Bob", "bob@yahoo.fr")
    chloe = ajouter_user(depot, "Martin", "Chloé", "chloe@gmail.com")
    ajouter_compte(depot, alice)   # ...-0001-000
    ajouter_compte(depot, bob)     # ...-0002-000
    ajouter_compte(depot, chloe)   # ...-0003-000
    return {"alice": alice, "bob": bob, "chloe": chloe}


@pytest.mark.parametrize(
    ("criteres", "attendus"),
    [
        ({}, ["alice", "bob", "chloe"]),
        ({"nom": "dupont"}, ["alice", "bob"]),
        ({"nom": "CHLO"}, ["chloe"]),
        ({"nom": "alice dupont"}, ["alice"]),
        ({"email": "gmail"}, ["alice", "chloe"]),
        ({"nom": "Dupont", "email": "gmail"}, ["alice"]),
        ({"numero_compte": "FR76KPBK111122223333 0002"}, ["bob"]),
        ({"numero_compte": "0003-000", "email": "yahoo"}, []),
        ({"nom": "  ", "email": None}, ["alice", "bob", "chloe"]),
    ],
)
def test_recherche_combinee(
    service: AdminService, annuaire: dict[str, User], criteres: dict[str, str | None],
    attendus: list[str],
) -> None:
    trouves = service.rechercher_clients(**criteres)
    assert sorted(trouves, key=lambda u: u.id) == [annuaire[n] for n in attendus]


# --- Comptes et historique ----------------------------------------------------
def test_lister_comptes(service: AdminService, depot: DepotMemoire, client: User) -> None:
    comptes = [ajouter_compte(depot, client), ajouter_compte(depot, client, classe=LivretA)]
    assert service.lister_comptes() == comptes
    assert service.comptes_du_client(client.id) == comptes


def test_compte_introuvable(service: AdminService) -> None:
    for methode in (service.bloquer_compte, service.debloquer_compte,
                    service.historique_compte, service.annuler_derniere_operation):
        with pytest.raises(CompteIntrouvableError):
            methode(999)


def test_historique_compte(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client)
    depot_t = ajouter_transaction(depot, TypeTransaction.DEPOT, "10.00", None, compte.id)
    ajouter_transaction(depot, TypeTransaction.DEPOT, "5.00", None, 999)
    assert service.historique_compte(compte.id) == [depot_t]


@exige_z1
def test_bloquer_et_debloquer(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client)
    service.bloquer_compte(compte.id)
    relu = depot.trouver_compte(compte.id)
    assert relu is not None and relu.est_bloque
    service.debloquer_compte(compte.id)
    assert not compte.est_bloque


# --- RG13 : annulation --------------------------------------------------------
def test_rg13_rien_a_annuler(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client)
    with pytest.raises(AucuneOperationAAnnulerError):
        service.annuler_derniere_operation(compte.id)


@exige_z1
def test_rg13_annuler_un_depot(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client, solde="50.00")
    depot_t = ajouter_transaction(depot, TypeTransaction.DEPOT, "50.00", None, compte.id)

    annulation = service.annuler_derniere_operation(compte.id)

    assert compte.solde == Decimal("0.00")
    assert annulation.type is TypeTransaction.ANNULATION
    assert (annulation.compte_source_id, annulation.compte_destinataire_id) == (compte.id, None)
    assert annulation.montant == Decimal("50.00")
    assert annulation.date == HEURE_FIXE
    assert f"n°{depot_t.id}" in annulation.libelle
    assert depot.lister_transactions()[-1] == annulation


@exige_z1
def test_rg13_annuler_un_retrait(service: AdminService, depot: DepotMemoire, client: User) -> None:
    compte = ajouter_compte(depot, client, solde="70.00")
    ajouter_transaction(depot, TypeTransaction.RETRAIT, "30.00", compte.id, None)
    service.annuler_derniere_operation(compte.id)
    assert compte.solde == Decimal("100.00")


@exige_z1
@pytest.mark.parametrize("cote", ["emetteur", "destinataire"])
def test_rg13_annuler_un_virement_restaure_les_deux_soldes(
    service: AdminService, depot: DepotMemoire, client: User, cote: str
) -> None:
    a = ajouter_compte(depot, client, solde="70.00")
    b = ajouter_compte(depot, client, solde="30.00", classe=LivretA)
    ajouter_transaction(depot, TypeTransaction.VIREMENT_EMIS, "30.00", a.id, b.id)
    ajouter_transaction(depot, TypeTransaction.VIREMENT_RECU, "30.00", a.id, b.id)

    service.annuler_derniere_operation(a.id if cote == "emetteur" else b.id)

    assert (a.solde, b.solde) == (Decimal("100.00"), Decimal("0.00"))
    # une seule annulation pour le virement : les deux comptes n'ont plus rien à annuler
    for compte in (a, b):
        with pytest.raises(AucuneOperationAAnnulerError):
            service.annuler_derniere_operation(compte.id)


@exige_z1
def test_rg13_une_annulation_ne_s_annule_pas(
    service: AdminService, depot: DepotMemoire, client: User
) -> None:
    compte = ajouter_compte(depot, client, solde="10.00")
    ajouter_transaction(depot, TypeTransaction.DEPOT, "10.00", None, compte.id)
    service.annuler_derniere_operation(compte.id)
    with pytest.raises(AucuneOperationAAnnulerError):
        service.annuler_derniere_operation(compte.id)


@exige_z1
def test_rg13_annulation_refusee_si_solde_insuffisant(
    service: AdminService, depot: DepotMemoire, client: User
) -> None:
    """EC3 : le destinataire a déjà dépensé l'argent, rien n'est modifié."""
    a = ajouter_compte(depot, client, solde="70.00")
    b = ajouter_compte(depot, client, solde="5.00")
    ajouter_transaction(depot, TypeTransaction.VIREMENT_EMIS, "30.00", a.id, b.id)
    ajouter_transaction(depot, TypeTransaction.VIREMENT_RECU, "30.00", a.id, b.id)
    nb_avant = len(depot.lister_transactions())

    with pytest.raises(SoldeInsuffisantError):
        service.annuler_derniere_operation(a.id)
    relu = depot.trouver_compte(a.id)
    assert relu is not None and relu.solde == Decimal("70.00")
    assert len(depot.lister_transactions()) == nb_avant


@exige_z1
def test_rg13_annulation_refusee_si_compte_bloque(
    service: AdminService, depot: DepotMemoire, client: User
) -> None:
    compte = ajouter_compte(depot, client, solde="10.00")
    ajouter_transaction(depot, TypeTransaction.DEPOT, "10.00", None, compte.id)
    service.bloquer_compte(compte.id)
    with pytest.raises(CompteBloqueError):
        service.annuler_derniere_operation(compte.id)


# --- Statistiques -------------------------------------------------------------
def test_statistiques(service: AdminService, depot: DepotMemoire, client: User) -> None:
    autre = ajouter_user(depot, "Autre", "Bob", "bob@test.fr")
    ajouter_compte(depot, client, solde="100.50")
    ajouter_compte(depot, client, solde="0.25", classe=LivretA)
    ajouter_compte(depot, autre, solde="1000.00")
    stats = service.statistiques()
    assert stats.nb_clients == 2  # l'admin n'est pas compté
    assert stats.nb_comptes == 3
    assert stats.total_depots == Decimal("1100.75")


def test_statistiques_banque_vide(service: AdminService) -> None:
    stats = service.statistiques()
    assert (stats.nb_clients, stats.nb_comptes, stats.total_depots) == (0, 0, Decimal("0.00"))
