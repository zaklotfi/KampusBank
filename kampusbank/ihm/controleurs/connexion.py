"""Contrôleurs des écrans de connexion et d'inscription (O1)."""

from __future__ import annotations

from collections.abc import Callable

from kampusbank.domaine import User
from kampusbank.domaine.exceptions import MotDePasseInvalideError
from kampusbank.ihm.controleurs.base import Controleur, Vue
from kampusbank.ihm.presentation import lire_date
from kampusbank.service import AuthService


class ControleurConnexion(Controleur[Vue]):
    """Connexion d'un client ou d'un administrateur."""

    def __init__(self, auth: AuthService, au_succes: Callable[[User], None]) -> None:
        self._auth = auth
        self._au_succes = au_succes

    def connecter(self, email: str, mot_de_passe: str) -> None:
        """Ouvre l'espace de l'utilisateur, ou affiche pourquoi c'est refusé."""
        with self._erreurs_affichees():
            self._au_succes(self._auth.connecter(email, mot_de_passe))


class ControleurInscription(Controleur[Vue]):
    """Création d'un compte client."""

    def __init__(self, auth: AuthService, au_succes: Callable[[User], None]) -> None:
        self._auth = auth
        self._au_succes = au_succes

    def inscrire(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: str,
        mot_de_passe: str,
        confirmation: str,
    ) -> None:
        """Transmet la saisie au service, qui valide tous les champs (EC5)."""
        with self._erreurs_affichees():
            verifier_confirmation(mot_de_passe, confirmation)
            user = self._auth.inscrire(
                nom=nom,
                prenom=prenom,
                email=email,
                telephone=telephone,
                adresse=adresse,
                date_naissance=lire_date(date_naissance, "date de naissance"),
                mot_de_passe=mot_de_passe,
            )
            self._au_succes(user)


def verifier_confirmation(mot_de_passe: str, confirmation: str) -> None:
    """Vérifie la double saisie. C'est propre au formulaire : le service ne la voit pas."""
    if mot_de_passe != confirmation:
        raise MotDePasseInvalideError("Les deux mots de passe ne sont pas identiques.")
