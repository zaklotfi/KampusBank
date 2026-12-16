"""Tests du bloc D1 : Session (RG2) et AuthService (RG1, RG3, RG14 à RG16).

L'horloge est fixée : on avance de 15 minutes sans attendre (RG3).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from kampusbank.config import Config
from kampusbank.domaine import User
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    EmailDejaUtiliseError,
    EmailInvalideError,
    IdentifiantsInvalidesError,
    MotDePasseInvalideError,
    NonConnecteError,
    TelephoneInvalideError,
    UtilisateurBloqueError,
    ValidationError,
)
from kampusbank.persistance import DepotMemoire
from kampusbank.service import Session
from kampusbank.service.auth_service import AuthService
from kampusbank.service.securite import verifier_mot_de_passe
from tests.conftest import HEURE_FIXE

MOT_DE_PASSE = "Secret12"


class HorlogeFixe:
    """Horloge de test qu'on peut avancer à la main."""

    def __init__(self, debut: datetime) -> None:
        self.maintenant = debut

    def __call__(self) -> datetime:
        return self.maintenant

    def avancer(self, minutes: float) -> None:
        self.maintenant += timedelta(minutes=minutes)


@pytest.fixture
def horloge() -> HorlogeFixe:
    return HorlogeFixe(HEURE_FIXE)


@pytest.fixture
def auth(depot: DepotMemoire, session: Session, config: Config, horloge: HorlogeFixe) -> AuthService:
    return AuthService(depot, session, config, horloge=horloge)


def inscrire_alice(auth: AuthService, email: str = "alice@test.fr") -> User:
    return auth.inscrire(
        "Dupont", "Alice", email, "06 12 34 56 78", "2 rue des Tests", date(2000, 5, 17),
        MOT_DE_PASSE,
    )


# --- RG2 : Session ----------------------------------------------------------
def test_session_vide_refuse_tout(session: Session) -> None:
    with pytest.raises(NonConnecteError):
        session.exiger_connexion()
    with pytest.raises(NonConnecteError):
        session.exiger_admin()


def test_client_connecte_n_est_pas_admin(session: Session, client: User) -> None:
    session.ouvrir(client)
    assert session.exiger_connexion() is client
    with pytest.raises(AccesRefuseError):
        session.exiger_admin()


def test_admin_connecte(auth: AuthService, depot: DepotMemoire, session: Session) -> None:
    auth.creer_admin_initial()
    auth.connecter("admin@test.fr", "Admin1234")
    assert session.exiger_admin().admin


# --- Inscription ------------------------------------------------------------
def test_inscription_valide_et_nettoie(auth: AuthService, depot: DepotMemoire) -> None:
    user = auth.inscrire(
        " Dupont ", "Alice", " Alice@Test.FR ", "06 12 34 56 78", "2 rue des Tests",
        date(2000, 5, 17), MOT_DE_PASSE,
    )
    assert depot.trouver_user(user.id) is user
    assert user.email == "alice@test.fr"
    assert user.nom == "Dupont"
    assert user.telephone == "0612345678"
    assert not user.admin


def test_rg1_mot_de_passe_hache(auth: AuthService) -> None:
    user = inscrire_alice(auth)
    assert MOT_DE_PASSE not in user.mot_de_passe_hash
    assert verifier_mot_de_passe(MOT_DE_PASSE, user.mot_de_passe_hash)


def test_inscription_email_unique_sans_casse(auth: AuthService) -> None:
    inscrire_alice(auth)
    with pytest.raises(EmailDejaUtiliseError):
        inscrire_alice(auth, email="ALICE@test.fr")


@pytest.mark.parametrize(
    ("champ", "valeur", "erreur"),
    [
        ("email", "pas-un-email", EmailInvalideError),
        ("telephone", "123", TelephoneInvalideError),
        ("mot_de_passe", "faible", MotDePasseInvalideError),
        ("nom", "   ", ValidationError),
        ("date_naissance", date(2030, 1, 1), ValidationError),
    ],
)
def test_inscription_refusee(
    auth: AuthService, depot: DepotMemoire, champ: str, valeur: object, erreur: type[Exception]
) -> None:
    champs: dict[str, object] = {
        "nom": "Dupont", "prenom": "Alice", "email": "alice@test.fr",
        "telephone": "0612345678", "adresse": "2 rue", "date_naissance": date(2000, 5, 17),
        "mot_de_passe": MOT_DE_PASSE,
    }
    champs[champ] = valeur
    with pytest.raises(erreur):
        auth.inscrire(**champs)  # type: ignore[arg-type]
    assert depot.lister_users() == []


# --- Connexion --------------------------------------------------------------
def test_connexion_ouvre_la_session(auth: AuthService, session: Session) -> None:
    user = inscrire_alice(auth)
    assert auth.connecter(" ALICE@test.fr ", MOT_DE_PASSE) is user
    assert session.utilisateur is user


def test_deconnexion(auth: AuthService, session: Session) -> None:
    inscrire_alice(auth)
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    auth.deconnecter()
    assert session.utilisateur is None


def test_email_inconnu_et_mauvais_mot_de_passe_meme_message(auth: AuthService) -> None:
    inscrire_alice(auth)
    with pytest.raises(IdentifiantsInvalidesError) as inconnu:
        auth.connecter("bob@test.fr", MOT_DE_PASSE)
    with pytest.raises(IdentifiantsInvalidesError) as mauvais:
        auth.connecter("alice@test.fr", "Mauvais99")
    assert str(inconnu.value) == str(mauvais.value)


def test_succes_remet_les_echecs_a_zero(auth: AuthService) -> None:
    user = inscrire_alice(auth)
    for _ in range(4):
        with pytest.raises(IdentifiantsInvalidesError):
            auth.connecter("alice@test.fr", "Mauvais99")
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    assert user.echecs_connexion == 0


# --- RG3 : blocage après 5 échecs pendant 15 minutes ------------------------
def echouer(auth: AuthService, fois: int) -> None:
    for _ in range(fois):
        with pytest.raises((IdentifiantsInvalidesError, UtilisateurBloqueError)):
            auth.connecter("alice@test.fr", "Mauvais99")


def test_rg3_cinquieme_echec_bloque(auth: AuthService, session: Session) -> None:
    user = inscrire_alice(auth)
    echouer(auth, 4)
    with pytest.raises(UtilisateurBloqueError, match="15 minutes"):
        auth.connecter("alice@test.fr", "Mauvais99")
    assert user.bloque_jusqu_a == HEURE_FIXE + timedelta(minutes=15)
    # même le bon mot de passe est refusé pendant le blocage
    with pytest.raises(UtilisateurBloqueError):
        auth.connecter("alice@test.fr", MOT_DE_PASSE)
    assert session.utilisateur is None


def test_rg3_toujours_bloque_a_14_minutes_59(auth: AuthService, horloge: HorlogeFixe) -> None:
    inscrire_alice(auth)
    echouer(auth, 5)
    horloge.avancer(14 + 59 / 60)
    with pytest.raises(UtilisateurBloqueError, match="1 minute"):
        auth.connecter("alice@test.fr", MOT_DE_PASSE)


def test_rg3_debloque_apres_15_minutes(auth: AuthService, horloge: HorlogeFixe) -> None:
    user = inscrire_alice(auth)
    echouer(auth, 5)
    horloge.avancer(15)
    assert auth.connecter("alice@test.fr", MOT_DE_PASSE) is user
    assert user.bloque_jusqu_a is None


def test_rg3_compteur_repart_de_zero_apres_blocage(auth: AuthService, horloge: HorlogeFixe) -> None:
    inscrire_alice(auth)
    echouer(auth, 5)
    horloge.avancer(15)
    # un seul échec après le blocage ne rebloque pas
    with pytest.raises(IdentifiantsInvalidesError):
        auth.connecter("alice@test.fr", "Mauvais99")


def test_rg3_valeurs_lues_dans_la_config(
    depot: DepotMemoire, session: Session, config: Config, horloge: HorlogeFixe
) -> None:
    """EC7 : rien n'est écrit en dur, 2 échecs et 3 minutes si la config le dit."""
    from dataclasses import replace

    auth = AuthService(
        depot, session, replace(config, max_echecs_connexion=2, duree_blocage_minutes=3),
        horloge=horloge,
    )
    user = inscrire_alice(auth)
    echouer(auth, 2)
    assert user.bloque_jusqu_a == HEURE_FIXE + timedelta(minutes=3)


# --- Profil -----------------------------------------------------------------
def test_modifier_profil_sans_connexion(auth: AuthService) -> None:
    with pytest.raises(NonConnecteError):
        auth.modifier_profil(nom="X")


def test_modifier_profil(auth: AuthService) -> None:
    user = inscrire_alice(auth)
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    auth.modifier_profil(prenom="Alicia", email="Alicia@Test.fr", mot_de_passe="Nouveau99")
    assert user.prenom == "Alicia"
    assert user.nom == "Dupont"  # None = inchangé
    assert user.email == "alicia@test.fr"
    auth.deconnecter()
    auth.connecter("alicia@test.fr", "Nouveau99")


def test_modifier_profil_garder_son_propre_email(auth: AuthService) -> None:
    inscrire_alice(auth)
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    auth.modifier_profil(email="alice@test.fr")


def test_modifier_profil_email_d_un_autre(auth: AuthService) -> None:
    inscrire_alice(auth, email="bob@test.fr")
    user = inscrire_alice(auth)
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    with pytest.raises(EmailDejaUtiliseError):
        auth.modifier_profil(email="bob@test.fr")
    assert user.email == "alice@test.fr"


def test_modifier_profil_rien_change_si_une_erreur(auth: AuthService) -> None:
    user = inscrire_alice(auth)
    auth.connecter("alice@test.fr", MOT_DE_PASSE)
    with pytest.raises(TelephoneInvalideError):
        auth.modifier_profil(nom="Martin", telephone="123")
    assert user.nom == "Dupont"


# --- Admin initial ----------------------------------------------------------
def test_creer_admin_initial_une_seule_fois(auth: AuthService, depot: DepotMemoire) -> None:
    auth.creer_admin_initial()
    auth.creer_admin_initial()
    admins = [u for u in depot.lister_users() if u.admin]
    assert len(admins) == 1
    assert admins[0].email == "admin@test.fr"
    assert "Admin1234" not in admins[0].mot_de_passe_hash
