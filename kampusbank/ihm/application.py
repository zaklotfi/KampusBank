"""Fenêtre principale : crée chaque écran avec son contrôleur et passe de l'un à l'autre."""

from __future__ import annotations

import tkinter as tk
import traceback
from collections.abc import Callable
from decimal import Decimal
from tkinter import messagebox
from types import TracebackType

from kampusbank.domaine import User
from kampusbank.ihm.controleurs import (
    ControleurAdmin,
    ControleurClient,
    ControleurConnexion,
    ControleurInscription,
)
from kampusbank.ihm.vues.admin import EcranAdmin
from kampusbank.ihm.vues.client import EcranClient
from kampusbank.ihm.vues.composants import Ecran
from kampusbank.ihm.vues.connexion import EcranConnexion, EcranInscription
from kampusbank.ihm.vues.theme import appliquer_theme, echelle
from kampusbank.service import AdminService, AuthService, CompteService, OperationService
from kampusbank.service.validation import valider_montant

LARGEUR, HAUTEUR = 1200, 780  # pixels, pour un écran à 100 %


class Application:
    """Application graphique. Reçoit les services, ne connaît pas le dépôt (EC1)."""

    def __init__(
        self,
        auth: AuthService,
        comptes: CompteService,
        operations: OperationService,
        admin: AdminService,
        convertir_montant: Callable[[str], Decimal] = valider_montant,
    ) -> None:
        self._auth = auth
        self._comptes = comptes
        self._operations = operations
        self._admin = admin
        self._convertir_montant = convertir_montant
        self._ecran: Ecran | None = None

        self.racine = tk.Tk()
        self.racine.title("KampusBank")
        self._dimensionner()
        # tkinter appelle cette méthode quand un bouton provoque une erreur imprévue
        self.racine.report_callback_exception = self._erreur_inattendue
        appliquer_theme(self.racine)
        self.afficher_connexion()

    def _dimensionner(self) -> None:
        """Taille adaptée à l'agrandissement de l'écran, sans jamais en dépasser."""
        agrandir = echelle(self.racine)
        largeur = min(round(LARGEUR * agrandir), self.racine.winfo_screenwidth() - 40)
        hauteur = min(round(HAUTEUR * agrandir), self.racine.winfo_screenheight() - 120)
        self.racine.geometry(f"{largeur}x{hauteur}+20+10")
        self.racine.minsize(round(largeur * 0.9), round(hauteur * 0.9))

    def lancer(self) -> None:
        """Affiche la fenêtre jusqu'à sa fermeture."""
        self.racine.mainloop()

    # --- Écrans ---------------------------------------------------------------
    def afficher_connexion(self, email: str = "") -> None:
        """Écran de connexion."""
        controleur = ControleurConnexion(self._auth, au_succes=self._ouvrir_espace)
        ecran = EcranConnexion(self.racine, controleur, self.afficher_inscription, email)
        controleur.attacher(ecran)
        self._changer_ecran(ecran)

    def afficher_inscription(self) -> None:
        """Écran d'inscription."""
        controleur = ControleurInscription(self._auth, au_succes=self._apres_inscription)
        ecran = EcranInscription(self.racine, controleur, self.afficher_connexion)
        controleur.attacher(ecran)
        self._changer_ecran(ecran)

    def _apres_inscription(self, user: User) -> None:
        self.afficher_connexion(user.email)
        if self._ecran is not None:
            self._ecran.afficher_succes("Compte créé. Vous pouvez vous connecter.")

    def _ouvrir_espace(self, user: User) -> None:
        """Espace administrateur ou client, selon le rôle."""
        if user.admin:
            self._ouvrir_admin(user)
        else:
            self._ouvrir_client(user)

    def _ouvrir_client(self, user: User) -> None:
        controleur = ControleurClient(
            user,
            self._auth,
            self._comptes,
            self._operations,
            self.afficher_connexion,
            self._convertir_montant,
        )
        ecran = EcranClient(self.racine, controleur)
        controleur.attacher(ecran)
        self._changer_ecran(ecran)
        controleur.demarrer()

    def _ouvrir_admin(self, user: User) -> None:
        controleur = ControleurAdmin(self._auth, self._admin, self.afficher_connexion)
        ecran = EcranAdmin(self.racine, controleur, user.nom_complet)
        controleur.attacher(ecran)
        self._changer_ecran(ecran)
        controleur.demarrer()

    def _changer_ecran(self, ecran: Ecran) -> None:
        if self._ecran is not None:
            self._ecran.destroy()
        self._ecran = ecran
        ecran.pack(fill="both", expand=True)

    # --- Bugs -------------------------------------------------------------------
    def _erreur_inattendue(
        self, type_: type[BaseException], erreur: BaseException, trace: TracebackType | None
    ) -> None:
        """Un bug n'est jamais masqué (EC4) : trace dans la console et message à l'écran."""
        traceback.print_exception(type_, erreur, trace)
        messagebox.showerror(
            "Erreur inattendue", f"{type_.__name__} : {erreur}", parent=self.racine
        )
