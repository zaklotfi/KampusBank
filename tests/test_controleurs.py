"""Contrôleurs de l'IHM, testés avec des services bidon et sans ouvrir de fenêtre."""

from __future__ import annotations

import ast
import inspect
from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

import kampusbank.ihm
from kampusbank.domaine import CompteBancaire, TypeTransaction, User
from kampusbank.domaine.exceptions import ChampObligatoireError, KampusBankError, ValidationError
from kampusbank.ihm.controleurs import (
    ControleurAdmin,
    ControleurClient,
    ControleurConnexion,
    ControleurInscription,
)
from kampusbank.ihm.presentation import (
    LigneHistorique,
    PointSolde,
    evolution_solde,
    formater_montant,
    formater_variation,
    lire_date,
)
from kampusbank.service import (
    AdminService,
    AuthService,
    CompteService,
    OperationService,
    Statistiques,
)

from .faux_services import (
    MOT_DE_PASSE,
    FausseBanque,
    FauxAdminService,
    FauxAuthService,
    FauxCompteService,
    FauxOperationService,
    faux_valider_montant,
)

ALICE, BOB = 2, 3
COURANT, LIVRET, COMPTE_DE_BOB = 1, 2, 3


class FausseVue:
    """Retient ce que les contrôleurs demandent d'afficher."""

    def __init__(self) -> None:
        self.erreurs: list[str] = []
        self.succes: list[str] = []
        self.questions: list[str] = []
        self.reponse = True
        self.fichier: Path | None = None
        self.user: User | None = None
        self.types: dict[str, str] = {}
        self.clients: list[User] = []
        self.comptes: list[CompteBancaire] = []
        self.proprietaires: dict[int, str] = {}
        self.detail: tuple[CompteBancaire, list[PointSolde]] | None = None
        self.fiche: tuple[User, list[CompteBancaire]] | None = None
        self.lignes: list[LigneHistorique] = []
        self.statistiques: Statistiques | None = None
        self.operations_videes = False

    def afficher_erreur(self, message: str) -> None:
        self.erreurs.append(message)

    def afficher_succes(self, message: str) -> None:
        self.succes.append(message)

    def confirmer(self, titre: str, question: str) -> bool:
        self.questions.append(question)
        return self.reponse

    def afficher_profil(self, user: User) -> None:
        self.user = user

    def afficher_types_compte(self, types: dict[str, str]) -> None:
        self.types = types

    def afficher_comptes(
        self, comptes: Sequence[CompteBancaire], proprietaires: dict[int, str] | None = None
    ) -> None:
        self.comptes = list(comptes)
        self.proprietaires = proprietaires or {}

    def afficher_detail(self, compte: CompteBancaire, points: Sequence[PointSolde]) -> None:
        self.detail = (compte, list(points))

    def effacer_detail(self) -> None:
        self.detail = None

    def afficher_historique(self, lignes: Sequence[LigneHistorique]) -> None:
        self.lignes = list(lignes)

    def vider_operations(self) -> None:
        self.operations_videes = True

    def demander_fichier_csv(self) -> Path | None:
        return self.fichier

    def afficher_clients(self, clients: Sequence[User]) -> None:
        self.clients = list(clients)

    def afficher_client(self, client: User, comptes: Sequence[CompteBancaire]) -> None:
        self.fiche = (client, list(comptes))

    def effacer_client(self) -> None:
        self.fiche = None

    def afficher_statistiques(self, statistiques: Statistiques) -> None:
        self.statistiques = statistiques


@pytest.fixture
def banque() -> FausseBanque:
    return FausseBanque()


@pytest.fixture
def vue() -> FausseVue:
    return FausseVue()


@pytest.fixture
def deconnexions() -> list[str]:
    return []


@pytest.fixture
def espace_client(
    banque: FausseBanque, vue: FausseVue, deconnexions: list[str]
) -> ControleurClient:
    """Espace client d'Alice, déjà ouvert."""
    auth = FauxAuthService(banque)
    controleur = ControleurClient(
        auth.connecter("alice@test.fr", MOT_DE_PASSE),
        auth,
        FauxCompteService(banque),
        FauxOperationService(banque),
        a_la_deconnexion=lambda: deconnexions.append("ok"),
        convertir_montant=faux_valider_montant,
    )
    controleur.attacher(vue)
    controleur.demarrer()
    return controleur


@pytest.fixture
def espace_admin(
    banque: FausseBanque, vue: FausseVue, deconnexions: list[str]
) -> ControleurAdmin:
    """Espace administrateur, déjà ouvert."""
    controleur = ControleurAdmin(
        FauxAuthService(banque),
        FauxAdminService(banque),
        a_la_deconnexion=lambda: deconnexions.append("ok"),
    )
    controleur.attacher(vue)
    controleur.demarrer()
    return controleur


# --- Les services bidon restent fidèles aux contrats --------------------------
@pytest.mark.parametrize(
    ("faux", "vrai"),
    [
        (FauxAuthService, AuthService),
        (FauxCompteService, CompteService),
        (FauxOperationService, OperationService),
        (FauxAdminService, AdminService),
    ],
)
def test_services_bidon_ont_les_memes_signatures(faux: type, vrai: type) -> None:
    for nom, methode in inspect.getmembers(vrai, inspect.isfunction):
        if not nom.startswith("_"):
            assert inspect.signature(getattr(faux, nom)) == inspect.signature(methode), nom


# --- Règles d'architecture ------------------------------------------------------
def _fichiers_ihm(dossier: str = "") -> list[Path]:
    return sorted((Path(kampusbank.ihm.__file__).parent / dossier).rglob("*.py"))


def _imports(fichier: Path) -> set[str]:
    noms: set[str] = set()
    for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
        if isinstance(noeud, ast.Import):
            noms |= {alias.name for alias in noeud.names}
        elif isinstance(noeud, ast.ImportFrom):
            noms.add(noeud.module or "")
    return noms


def test_ihm_n_importe_pas_la_persistance() -> None:
    """EC1 : l'interface ne passe que par les services."""
    for fichier in _fichiers_ihm():
        assert not any(n.startswith("kampusbank.persistance") for n in _imports(fichier)), fichier


def test_controleurs_n_importent_pas_tkinter() -> None:
    """EC8 : un contrôleur ne dépend pas de la bibliothèque graphique."""
    for fichier in _fichiers_ihm("controleurs"):
        assert not any(n.split(".")[0] == "tkinter" for n in _imports(fichier)), fichier


def test_aucun_except_vide() -> None:
    """EC4 : ni « except: », ni « except ...: pass »."""
    for fichier in _fichiers_ihm():
        for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
            if isinstance(noeud, ast.ExceptHandler):
                assert noeud.type is not None, fichier
                assert not all(isinstance(n, ast.Pass) for n in noeud.body), fichier


# --- Connexion et inscription (O1) ------------------------------------------------
def test_connexion_reussie(banque: FausseBanque, vue: FausseVue) -> None:
    ouverts: list[User] = []
    controleur = ControleurConnexion(FauxAuthService(banque), ouverts.append)
    controleur.attacher(vue)
    controleur.connecter("alice@test.fr", MOT_DE_PASSE)
    assert [u.id for u in ouverts] == [ALICE]
    assert vue.erreurs == []


def test_connexion_refusee_affiche_le_message(banque: FausseBanque, vue: FausseVue) -> None:
    ouverts: list[User] = []
    controleur = ControleurConnexion(FauxAuthService(banque), ouverts.append)
    controleur.attacher(vue)
    controleur.connecter("alice@test.fr", "faux")
    assert ouverts == []
    assert vue.erreurs == ["Email ou mot de passe incorrect."]


SAISIE = {
    "nom": "Durand",
    "prenom": "Chloé",
    "email": "chloe@test.fr",
    "telephone": "0611111111",
    "adresse": "3 rue des Tests",
    "date_naissance": "31/12/2001",
    "mot_de_passe": "Secret123",
    "confirmation": "Secret123",
}


def test_inscription_reussie(banque: FausseBanque, vue: FausseVue) -> None:
    inscrits: list[User] = []
    controleur = ControleurInscription(FauxAuthService(banque), inscrits.append)
    controleur.attacher(vue)
    controleur.inscrire(**SAISIE)
    assert vue.erreurs == []
    assert inscrits[0].date_naissance == date(2001, 12, 31)


@pytest.mark.parametrize(
    ("champ", "valeur", "extrait"),
    [
        ("confirmation", "Autre123", "pas identiques"),
        ("date_naissance", "2001-12-31", "JJ/MM/AAAA"),
        ("date_naissance", "31/02/2001", "JJ/MM/AAAA"),
        ("date_naissance", "", "obligatoire"),
        ("email", "chloe", "email invalide"),  # erreur venant du service
    ],
)
def test_inscription_refusee(
    banque: FausseBanque, vue: FausseVue, champ: str, valeur: str, extrait: str
) -> None:
    inscrits: list[User] = []
    controleur = ControleurInscription(FauxAuthService(banque), inscrits.append)
    controleur.attacher(vue)
    controleur.inscrire(**{**SAISIE, champ: valeur})
    assert inscrits == []
    assert len(vue.erreurs) == 1
    assert extrait in vue.erreurs[0]


# --- Erreurs (O3) -------------------------------------------------------------------
@pytest.mark.parametrize(
    ("erreur", "attendu"),
    [(KampusBankError("Message clair"), "Message clair"), (ValidationError(), "ValidationError")],
)
def test_toute_erreur_metier_est_affichee(
    vue: FausseVue, erreur: KampusBankError, attendu: str
) -> None:
    controleur = ControleurConnexion(_service_qui_leve(erreur), lambda _: None)
    controleur.attacher(vue)
    controleur.connecter("a", "b")
    assert vue.erreurs == [attendu]


def test_un_bug_n_est_pas_masque(vue: FausseVue) -> None:
    controleur = ControleurConnexion(_service_qui_leve(ZeroDivisionError()), lambda _: None)
    controleur.attacher(vue)
    with pytest.raises(ZeroDivisionError):
        controleur.connecter("a", "b")


def _service_qui_leve(erreur: Exception) -> FauxAuthService:
    class ServiceEnPanne(FauxAuthService):
        def connecter(self, email: str, mot_de_passe: str) -> User:
            raise erreur

    return ServiceEnPanne(FausseBanque())


# --- Espace client (O2) ---------------------------------------------------------------
def test_ouverture_de_l_espace_client(espace_client: ControleurClient, vue: FausseVue) -> None:
    assert vue.user is not None and vue.user.id == ALICE
    assert [c.id for c in vue.comptes] == [COURANT, LIVRET]
    assert vue.types["LIVRET_A"] == "Livret A"
    assert vue.erreurs == []


def test_historique_un_virement_interne_donne_deux_lignes(
    espace_client: ControleurClient, vue: FausseVue
) -> None:
    virements = [(li.compte.id, li.variation) for li in vue.lignes if "Virement" in li.libelle_type]
    assert sorted(virements) == [(COURANT, Decimal("-300.00")), (LIVRET, Decimal("300.00"))]


def test_detail_reconstitue_l_evolution_du_solde(
    espace_client: ControleurClient, vue: FausseVue
) -> None:
    espace_client.voir_compte(COURANT)
    assert vue.detail is not None
    compte, points = vue.detail
    assert [p.solde for p in points] == [Decimal(s) for s in ("0", "1500", "1300", "1000")]
    assert points[-1].solde == compte.solde


def test_ouvrir_un_compte(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.ouvrir_compte("PEL")
    assert [c.type for c in vue.comptes] == ["COURANT", "LIVRET_A", "PEL"]
    assert vue.succes[0].startswith("PEL ouvert")


def test_supprimer_un_compte_vide(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.ouvrir_compte("PEL")
    espace_client.supprimer_compte(vue.comptes[-1].id)
    assert [c.id for c in vue.comptes] == [COURANT, LIVRET]
    assert len(vue.questions) == 1


def test_supprimer_refuse_par_le_service(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.supprimer_compte(COURANT)
    assert "0,00 €" in vue.erreurs[0]
    assert len(vue.comptes) == 2


def test_supprimer_annule_par_l_utilisateur(
    espace_client: ControleurClient, vue: FausseVue
) -> None:
    espace_client.ouvrir_compte("PEL")
    vue.reponse = False
    espace_client.supprimer_compte(vue.comptes[-1].id)
    assert len(vue.comptes) == 3


def test_deposer(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.deposer(COURANT, "12,50", "Prime")
    assert vue.comptes[0].solde == Decimal("1012.50")
    assert vue.succes == ["Dépôt de 12,50 € effectué."]
    assert vue.operations_videes


def test_retirer(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.retirer(COURANT, "100", "")
    assert vue.comptes[0].solde == Decimal("900.00")


def test_virer_entre_ses_comptes(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.virer(COURANT, LIVRET, "50", "")
    assert [c.solde for c in vue.comptes] == [Decimal("950.00"), Decimal("350.00")]


def test_virer_par_iban(
    espace_client: ControleurClient, banque: FausseBanque, vue: FausseVue
) -> None:
    iban = banque.comptes[COMPTE_DE_BOB].iban
    espace_client.virer_par_iban(COURANT, f" {iban.lower()} ", "50", "")
    assert banque.comptes[COMPTE_DE_BOB].solde == Decimal("100.00")
    # Alice ne voit que sa propre ligne, pas celle du compte de Bob
    assert vue.lignes[0].compte.id == COURANT


@pytest.mark.parametrize(
    ("action", "extrait"),
    [
        (lambda c: c.retirer(COURANT, "1000,01", ""), "1 000,00 €"),
        (lambda c: c.retirer(LIVRET, "999", ""), "insuffisant"),
        (lambda c: c.deposer(COURANT, "abc", ""), "Montant invalide"),
        (lambda c: c.deposer(None, "10", ""), "Sélectionnez"),
        (lambda c: c.retirer(None, "10", ""), "Sélectionnez"),
        (lambda c: c.virer(COURANT, None, "10", ""), "créditer"),
        (lambda c: c.virer_par_iban(COURANT, "FR00", "10", ""), "IBAN"),
        (lambda c: c.supprimer_compte(None), "Sélectionnez"),
        (lambda c: c.ouvrir_compte(None), "type de compte"),
    ],
)
def test_operation_refusee(
    espace_client: ControleurClient,
    banque: FausseBanque,
    vue: FausseVue,
    action: Callable[[ControleurClient], None],
    extrait: str,
) -> None:
    """L'erreur est affichée, rien ne change et la saisie est conservée."""
    nombre = len(banque.transactions)
    action(espace_client)
    assert len(vue.erreurs) == 1
    assert extrait in vue.erreurs[0]
    assert vue.succes == []
    assert len(banque.transactions) == nombre
    assert not vue.operations_videes


def test_filtrer_par_compte_et_type(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.filtrer_historique(COURANT, TypeTransaction.RETRAIT, "", "")
    assert [li.variation for li in vue.lignes] == [Decimal("-200.00")]


def test_filtrer_par_periode_inclut_le_dernier_jour(
    espace_client: ControleurClient, vue: FausseVue
) -> None:
    espace_client.filtrer_historique(None, None, "02/12/2026", "03/12/2026")
    assert [li.libelle_type for li in vue.lignes] == ["Retrait", "Dépôt"]


@pytest.mark.parametrize(
    ("debut", "fin"), [("05/12/2026", "01/12/2026"), ("hier", ""), ("", "32/12/2026")]
)
def test_filtre_de_dates_invalide(
    espace_client: ControleurClient, vue: FausseVue, debut: str, fin: str
) -> None:
    avant = vue.lignes
    espace_client.filtrer_historique(None, None, debut, fin)
    assert len(vue.erreurs) == 1
    assert vue.lignes == avant


def test_exporter_csv(espace_client: ControleurClient, vue: FausseVue, tmp_path: Path) -> None:
    espace_client.deposer(COURANT, "10", "=1+1")
    vue.fichier = tmp_path / "releve.csv"
    espace_client.exporter_csv()
    lignes = vue.fichier.read_text(encoding="utf-8-sig").splitlines()
    assert lignes[0] == "Date;Compte;IBAN;Type;Libellé;Montant"
    assert len(lignes) == len(vue.lignes) + 1
    assert lignes[1].endswith(";Dépôt;'=1+1;10,00")  # une formule reste du texte


def test_exporter_csv_annule_ou_impossible(
    espace_client: ControleurClient, vue: FausseVue, tmp_path: Path
) -> None:
    espace_client.exporter_csv()  # l'utilisateur a fermé la fenêtre
    assert vue.erreurs == [] and vue.succes == []
    vue.fichier = tmp_path / "dossier_absent" / "releve.csv"
    espace_client.exporter_csv()
    assert "Impossible" in vue.erreurs[0]


def test_exporter_csv_sans_operation(espace_client: ControleurClient, vue: FausseVue) -> None:
    espace_client.filtrer_historique(COURANT, TypeTransaction.ANNULATION, "", "")
    espace_client.exporter_csv()
    assert vue.erreurs == ["Il n'y a aucune opération à exporter."]


def test_modifier_profil_sans_changer_le_mot_de_passe(
    espace_client: ControleurClient, banque: FausseBanque, vue: FausseVue
) -> None:
    espace_client.modifier_profil("Durand", "Alice", "alice@test.fr", "0611111111", "Ici", "", "")
    assert vue.user is not None and vue.user.nom == "Durand"
    assert banque.appels == ["modifier_profil(mot_de_passe=None)"]


def test_modifier_profil_confirmation_differente(
    espace_client: ControleurClient, banque: FausseBanque, vue: FausseVue
) -> None:
    espace_client.modifier_profil("D", "A", "a@test.fr", "0611111111", "Ici", "Secret123", "x")
    assert "pas identiques" in vue.erreurs[0]
    assert banque.appels == []


def test_deconnexion_client(
    espace_client: ControleurClient, banque: FausseBanque, deconnexions: list[str]
) -> None:
    espace_client.se_deconnecter()
    assert banque.connecte is None
    assert deconnexions == ["ok"]


# --- Espace administrateur (O4) ---------------------------------------------------------
def test_ouverture_de_l_espace_admin(espace_admin: ControleurAdmin, vue: FausseVue) -> None:
    assert [c.id for c in vue.clients] == [ALICE, BOB]
    assert len(vue.comptes) == 3
    assert vue.proprietaires[BOB] == "Bob Martin"
    assert vue.statistiques == Statistiques(2, 3, Decimal("1350.00"), Decimal("1550.00"))


@pytest.mark.parametrize(
    ("criteres", "attendus"),
    [
        (("dupont", "", ""), [ALICE]),
        (("", "bob@", ""), [BOB]),
        (("", "", "0003-000"), [BOB]),
        (("dupont", "bob@", ""), []),  # les critères se combinent (ET)
        (("", "", ""), [ALICE, BOB]),
    ],
)
def test_recherche_combinee(
    espace_admin: ControleurAdmin,
    vue: FausseVue,
    criteres: tuple[str, str, str],
    attendus: list[int],
) -> None:
    espace_admin.rechercher(*criteres)
    assert [c.id for c in vue.clients] == attendus


def test_modifier_un_client_garde_la_recherche(
    espace_admin: ControleurAdmin, vue: FausseVue
) -> None:
    espace_admin.rechercher("", "alice", "")
    espace_admin.modifier_client(ALICE, "Durand", "Alice", "alice@test.fr", "0611111111", "Ici")
    assert vue.fiche is not None and vue.fiche[0].nom == "Durand"
    assert [c.id for c in vue.clients] == [ALICE]
    assert vue.proprietaires[ALICE] == "Alice Durand"


def test_supprimer_un_client_apres_confirmation(
    espace_admin: ControleurAdmin, vue: FausseVue
) -> None:
    espace_admin.voir_client(ALICE)
    espace_admin.supprimer_client(ALICE)
    assert "Alice Dupont" in vue.questions[0]
    assert vue.fiche is None
    assert [c.id for c in vue.clients] == [BOB]
    assert [c.id for c in vue.comptes] == [COMPTE_DE_BOB]


def test_supprimer_un_client_refuse(espace_admin: ControleurAdmin, vue: FausseVue) -> None:
    vue.reponse = False
    espace_admin.supprimer_client(ALICE)
    assert len(vue.clients) == 2
    assert vue.succes == []


def test_bloquer_puis_debloquer(
    espace_admin: ControleurAdmin, banque: FausseBanque, vue: FausseVue
) -> None:
    espace_admin.bloquer_compte(COURANT)
    assert banque.comptes[COURANT].est_bloque
    espace_admin.debloquer_compte(COURANT)
    assert not banque.comptes[COURANT].est_bloque
    assert vue.succes == ["Compte bloqué.", "Compte débloqué."]


def test_annuler_la_derniere_operation(espace_admin: ControleurAdmin, vue: FausseVue) -> None:
    espace_admin.annuler_derniere_operation(COMPTE_DE_BOB)
    assert vue.comptes[-1].solde == Decimal("0.00")
    assert vue.lignes[0].libelle_type == "Annulation"
    espace_admin.annuler_derniere_operation(COMPTE_DE_BOB)
    assert vue.erreurs == ["Aucune opération à annuler."]


def test_annulation_refusee_par_l_utilisateur(
    espace_admin: ControleurAdmin, banque: FausseBanque, vue: FausseVue
) -> None:
    vue.reponse = False
    espace_admin.annuler_derniere_operation(COMPTE_DE_BOB)
    assert banque.comptes[COMPTE_DE_BOB].solde == Decimal("50.00")


def test_action_admin_sans_selection(espace_admin: ControleurAdmin, vue: FausseVue) -> None:
    espace_admin.bloquer_compte(None)
    espace_admin.debloquer_compte(None)
    espace_admin.annuler_derniere_operation(None)
    espace_admin.supprimer_client(None)
    espace_admin.modifier_client(None, "", "", "", "", "")
    assert len(vue.erreurs) == 5
    assert vue.questions == []


def test_deconnexion_admin(espace_admin: ControleurAdmin, deconnexions: list[str]) -> None:
    espace_admin.se_deconnecter()
    assert deconnexions == ["ok"]


# --- Mise en forme -------------------------------------------------------------------------
def test_formater_les_montants() -> None:
    assert formater_montant(Decimal("1234567.5")) == "1 234 567,50 €"
    assert formater_variation(Decimal(10)) == "+10,00 €"
    assert formater_variation(Decimal(-10)) == "-10,00 €"


def test_lire_date() -> None:
    assert lire_date(" 01/02/2003 ", "date") == date(2003, 2, 1)
    with pytest.raises(ChampObligatoireError):
        lire_date("  ", "date")


def test_evolution_sans_operation(banque: FausseBanque) -> None:
    compte = banque.comptes[LIVRET]
    points = evolution_solde(compte, [])
    assert points == [PointSolde(compte.date_creation, compte.solde)]
