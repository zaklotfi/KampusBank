"""Inscription, connexion, profil (RG1 à RG3, RG14 à RG16). À implémenter : bloc D1."""

from __future__ import annotations

from datetime import date, datetime

from kampusbank.config import Config
from kampusbank.domaine import User
from kampusbank.persistance import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session


class AuthService:
    """Gestion des utilisateurs côté authentification."""

    def __init__(
        self,
        depot: Depot,
        session: Session,
        config: Config,
        horloge: Horloge = datetime.now,
    ) -> None:
        self._depot = depot
        self._session = session
        self._config = config
        self._horloge = horloge

    def inscrire(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe: str,
    ) -> User:
        """Crée un client (admin=False) après validation (EC5) et hachage (RG1)."""
        raise NotImplementedError("Bloc D1 : inscrire")

    def connecter(self, email: str, mot_de_passe: str) -> User:
        """Ouvre la session.

        Lève IdentifiantsInvalidesError ou UtilisateurBloqueError (RG3 : après
        config.max_echecs_connexion échecs, blocage de config.duree_blocage_minutes).
        """
        raise NotImplementedError("Bloc D1 : connecter")

    def deconnecter(self) -> None:
        """Ferme la session."""
        raise NotImplementedError("Bloc D1 : deconnecter")

    def modifier_profil(
        self,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
        mot_de_passe: str | None = None,
    ) -> User:
        """Modifie le profil de l'utilisateur connecté (None = champ inchangé)."""
        raise NotImplementedError("Bloc D1 : modifier_profil")

    def creer_admin_initial(self) -> None:
        """Crée l'administrateur de config.admin_initial s'il n'existe pas encore."""
        raise NotImplementedError("Bloc D1 : creer_admin_initial")
