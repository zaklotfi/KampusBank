"""Écrans de connexion et d'inscription (O1).

Deux panneaux : la marque à gauche, le formulaire dans une carte à droite.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.controleurs import ControleurConnexion, ControleurInscription
from kampusbank.ihm.vues.composants import Ecran, Formulaire, carte

ATOUTS = (
    "Vos comptes courants, Livret A et PEL au même endroit",
    "Dépôts, retraits et virements par IBAN en quelques secondes",
    "Historique filtrable et export de vos relevés",
)


def _panneau_marque(parent: tk.Misc) -> None:
    """Panneau marine de gauche : nom de la banque, slogan et atouts."""
    panneau = ttk.Frame(parent, style="Marque.TFrame", padding=(48, 40))
    panneau.place(relx=0, rely=0, relwidth=0.42, relheight=1)
    centre = ttk.Frame(panneau, style="Marque.TFrame")
    centre.place(relx=0, rely=0.5, anchor="w")
    ttk.Label(centre, text="KampusBank", style="MarqueTitre.TLabel").pack(anchor="w")
    ttk.Label(centre, text="La banque des étudiants.", style="MarqueSlogan.TLabel").pack(
        anchor="w", pady=(4, 36)
    )
    for atout in ATOUTS:
        ttk.Label(centre, text=f"✓   {atout}", style="MarquePoint.TLabel", wraplength=380).pack(
            anchor="w", pady=7
        )
    ttk.Label(
        panneau, text="Projet Python – KampusBank 2026", style="MarquePied.TLabel"
    ).place(relx=0, rely=1, anchor="sw")


def _zone_formulaire(parent: tk.Misc, titre: str, sous_titre: str) -> ttk.Frame:
    """Moitié droite : une carte centrée avec un titre ; renvoie l'intérieur de la carte."""
    zone = ttk.Frame(parent)
    zone.place(relx=0.42, rely=0, relwidth=0.58, relheight=1)
    boite = carte(zone, padding=36)
    boite.place(relx=0.5, rely=0.5, anchor="center")
    ttk.Label(boite, text=titre, style="CarteMontant.TLabel").pack(anchor="w")
    ttk.Label(boite, text=sous_titre, style="CarteDiscret.TLabel").pack(anchor="w", pady=(2, 18))
    return boite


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
        _panneau_marque(self)
        boite = _zone_formulaire(self, "Connexion", "Accédez à votre espace KampusBank.")
        self._formulaire = Formulaire(boite, self._valider, largeur=34, etiquettes_au_dessus=True)
        self._formulaire.ajouter("email", "Adresse email")
        self._formulaire.ajouter("mot_de_passe", "Mot de passe", masque=True)
        self._formulaire.remplir(email=email)
        self._formulaire.pack(fill="x")
        ttk.Button(
            boite, text="Se connecter", style="Principal.TButton", command=self._valider
        ).pack(fill="x", pady=(22, 10))
        ttk.Button(boite, text="Créer un compte client", command=aller_inscription).pack(fill="x")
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
        _panneau_marque(self)
        boite = _zone_formulaire(
            self, "Ouvrir un compte", "Quelques informations et votre espace est prêt."
        )
        self._formulaire = Formulaire(boite, self._valider, largeur=22)
        self._formulaire.ajouter("nom", "Nom")
        self._formulaire.ajouter("prenom", "Prénom")
        self._formulaire.ajouter("email", "Email")
        self._formulaire.ajouter("telephone", "Téléphone")
        self._formulaire.ajouter("adresse", "Adresse")
        self._formulaire.ajouter("date_naissance", "Né(e) le (JJ/MM/AAAA)")
        self._formulaire.ajouter("mot_de_passe", "Mot de passe", masque=True)
        self._formulaire.ajouter("confirmation", "Confirmation", masque=True)
        self._formulaire.pack(fill="x")
        ttk.Label(
            boite,
            text="8 caractères minimum, dont une majuscule et un chiffre.",
            style="CarteDiscret.TLabel",
        ).pack(anchor="w", pady=(6, 0))
        boutons = ttk.Frame(boite, style="Blanc.TFrame")
        boutons.pack(fill="x", pady=(18, 0))
        ttk.Button(
            boutons, text="Créer mon compte", style="Principal.TButton", command=self._valider
        ).pack(side="right")
        ttk.Button(boutons, text="Retour", command=aller_connexion).pack(side="right", padx=8)
        self._formulaire.placer_curseur("nom")

    def _valider(self) -> None:
        self._controleur.inscrire(**self._formulaire.valeurs())
