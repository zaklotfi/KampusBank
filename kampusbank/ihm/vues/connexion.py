"""Écrans de connexion et d'inscription (O1)."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.controleurs import ControleurConnexion, ControleurInscription
from kampusbank.ihm.vues.composants import Ecran, Formulaire


class EcranConnexion(Ecran):
    """Saisie de l'email et du mot de passe."""

    def __init__(
        self,
        parent: tk.Misc,
        controleur: ControleurConnexion,
        aller_inscription: Callable[[], None],
        email: str = "",
    ) -> None:
        super().__init__(parent)
        self._controleur = controleur
        cadre = ttk.Frame(self, padding=30)
        cadre.pack(expand=True)
        ttk.Label(cadre, text="KampusBank", style="Titre.TLabel").pack()
        ttk.Label(cadre, text="Connectez-vous à votre espace", style="Discret.TLabel").pack(
            pady=(0, 20)
        )
        self._formulaire = Formulaire(cadre, self._valider)
        self._formulaire.ajouter("email", "Email")
        self._formulaire.ajouter("mot_de_passe", "Mot de passe", masque=True)
        self._formulaire.remplir(email=email)
        self._formulaire.pack(fill="x")
        ttk.Button(
            cadre, text="Se connecter", style="Principal.TButton", command=self._valider
        ).pack(fill="x", pady=(16, 8))
        ttk.Button(cadre, text="Créer un compte client", command=aller_inscription).pack(fill="x")
        self._formulaire.placer_curseur("mot_de_passe" if email else "email")

    def _valider(self) -> None:
        saisie = self._formulaire.valeurs()
        self._formulaire.remplir(mot_de_passe="")
        self._controleur.connecter(**saisie)


class EcranInscription(Ecran):
    """Formulaire de création d'un compte client."""

    def __init__(
        self,
        parent: tk.Misc,
        controleur: ControleurInscription,
        aller_connexion: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._controleur = controleur
        cadre = ttk.Frame(self, padding=30)
        cadre.pack(expand=True)
        ttk.Label(cadre, text="Créer un compte client", style="Titre.TLabel").pack(pady=(0, 16))
        self._formulaire = Formulaire(cadre, self._valider, largeur=40)
        self._formulaire.ajouter("nom", "Nom")
        self._formulaire.ajouter("prenom", "Prénom")
        self._formulaire.ajouter("email", "Email")
        self._formulaire.ajouter("telephone", "Téléphone")
        self._formulaire.ajouter("adresse", "Adresse")
        self._formulaire.ajouter("date_naissance", "Date de naissance (JJ/MM/AAAA)")
        self._formulaire.ajouter("mot_de_passe", "Mot de passe", masque=True)
        self._formulaire.ajouter("confirmation", "Confirmer le mot de passe", masque=True)
        self._formulaire.pack(fill="x")
        ttk.Button(
            cadre, text="Créer mon compte", style="Principal.TButton", command=self._valider
        ).pack(fill="x", pady=(16, 8))
        ttk.Button(cadre, text="Retour à la connexion", command=aller_connexion).pack(fill="x")
        self._formulaire.placer_curseur("nom")

    def _valider(self) -> None:
        self._controleur.inscrire(**self._formulaire.valeurs())
