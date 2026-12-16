"""Inscription, connexion, profil (RG1 à RG3, RG14 à RG16)."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from kampusbank.config import Config
from kampusbank.domaine import User
from kampusbank.domaine.exceptions import (
    EmailDejaUtiliseError,
    IdentifiantsInvalidesError,
    UtilisateurBloqueError,
    ValidationError,
)
from kampusbank.persistance import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.securite import hacher_mot_de_passe, verifier_mot_de_passe
from kampusbank.service.session import Session
from kampusbank.service.validation import (
    valider_email,
    valider_mot_de_passe,
    valider_obligatoire,
    valider_telephone,
)

# Même message que l'email existe ou non : on ne révèle pas qui est inscrit.
_MESSAGE_IDENTIFIANTS = "Email ou mot de passe incorrect."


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
        return self._creer_user(
            nom, prenom, email, telephone, adresse, date_naissance, mot_de_passe, admin=False
        )

    def connecter(self, email: str, mot_de_passe: str) -> User:
        """Ouvre la session.

        Lève IdentifiantsInvalidesError ou UtilisateurBloqueError (RG3 : après
        config.max_echecs_connexion échecs, blocage de config.duree_blocage_minutes).
        """
        user = self._depot.trouver_user_par_email(email.strip())
        if user is None:
            raise IdentifiantsInvalidesError(_MESSAGE_IDENTIFIANTS)

        maintenant = self._horloge()
        if user.bloque_jusqu_a is not None:
            if maintenant < user.bloque_jusqu_a:
                raise UtilisateurBloqueError(self._message_blocage(user.bloque_jusqu_a, maintenant))
            # le blocage est terminé : on repart de zéro
            user.bloque_jusqu_a = None
            user.echecs_connexion = 0

        if not verifier_mot_de_passe(mot_de_passe, user.mot_de_passe_hash):
            user.echecs_connexion += 1
            if user.echecs_connexion >= self._config.max_echecs_connexion:
                user.echecs_connexion = 0
                user.bloque_jusqu_a = maintenant + timedelta(
                    minutes=self._config.duree_blocage_minutes
                )
                self._depot.sauver_user(user)
                raise UtilisateurBloqueError(self._message_blocage(user.bloque_jusqu_a, maintenant))
            self._depot.sauver_user(user)
            raise IdentifiantsInvalidesError(_MESSAGE_IDENTIFIANTS)

        user.echecs_connexion = 0
        self._depot.sauver_user(user)
        self._session.ouvrir(user)
        return user

    def deconnecter(self) -> None:
        """Ferme la session."""
        self._session.fermer()

    def modifier_profil(
        self,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
        mot_de_passe: str | None = None,
    ) -> User:
        """Modifie le profil de l'utilisateur connecté (None = champ inchangé).

        Tout est validé avant de modifier quoi que ce soit : une erreur ne laisse
        pas le profil à moitié modifié.
        """
        user = self._session.exiger_connexion()

        nouveau_nom = valider_obligatoire(nom, "nom") if nom is not None else user.nom
        nouveau_prenom = (
            valider_obligatoire(prenom, "prénom") if prenom is not None else user.prenom
        )
        nouvelle_adresse = (
            valider_obligatoire(adresse, "adresse") if adresse is not None else user.adresse
        )
        nouveau_telephone = (
            valider_telephone(telephone) if telephone is not None else user.telephone
        )
        nouvel_email = user.email
        if email is not None:
            nouvel_email = valider_email(email)
            existant = self._depot.trouver_user_par_email(nouvel_email)
            if existant is not None and existant.id != user.id:
                raise EmailDejaUtiliseError(f"L'email {nouvel_email} est déjà utilisé.")
        nouveau_hash = (
            hacher_mot_de_passe(valider_mot_de_passe(mot_de_passe))
            if mot_de_passe is not None
            else None
        )

        user.nom = nouveau_nom
        user.prenom = nouveau_prenom
        user.adresse = nouvelle_adresse
        user.telephone = nouveau_telephone
        user.email = nouvel_email
        if nouveau_hash is not None:
            user.changer_mot_de_passe_hash(nouveau_hash)
        self._depot.sauver_user(user)
        return user

    def creer_admin_initial(self) -> None:
        """Crée l'administrateur de config.admin_initial s'il n'existe pas encore."""
        admin = self._config.admin_initial
        if self._depot.trouver_user_par_email(admin.email.strip()) is not None:
            return
        self._creer_user(
            admin.nom,
            admin.prenom,
            admin.email,
            admin.telephone,
            admin.adresse,
            admin.date_naissance,
            admin.mot_de_passe,
            admin=True,
        )

    # --- Interne --------------------------------------------------------------
    def _creer_user(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe: str,
        admin: bool,
    ) -> User:
        """Valide tous les champs (EC5), vérifie l'unicité de l'email puis enregistre."""
        nom = valider_obligatoire(nom, "nom")
        prenom = valider_obligatoire(prenom, "prénom")
        adresse = valider_obligatoire(adresse, "adresse")
        email = valider_email(email)
        telephone = valider_telephone(telephone)
        valider_mot_de_passe(mot_de_passe)
        if date_naissance > self._horloge().date():
            raise ValidationError("La date de naissance ne peut pas être dans le futur.")
        if self._depot.trouver_user_par_email(email) is not None:
            raise EmailDejaUtiliseError(f"L'email {email} est déjà utilisé.")

        user = User(
            id=self._depot.prochain_id_user(),
            nom=nom,
            prenom=prenom,
            email=email,
            telephone=telephone,
            adresse=adresse,
            date_naissance=date_naissance,
            mot_de_passe_hash=hacher_mot_de_passe(mot_de_passe),
            admin=admin,
        )
        self._depot.sauver_user(user)
        return user

    @staticmethod
    def _message_blocage(jusqu_a: datetime, maintenant: datetime) -> str:
        minutes = max(1, math.ceil((jusqu_a - maintenant).total_seconds() / 60))
        return (
            "Trop de tentatives échouées : connexion bloquée encore "
            f"{minutes} minute{'s' if minutes > 1 else ''}."
        )
