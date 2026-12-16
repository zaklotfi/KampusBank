"""Espace administrateur (O4) : clients, comptes, statistiques."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Sequence
from tkinter import ttk

from kampusbank.domaine import CompteBancaire, User
from kampusbank.ihm.controleurs import ControleurAdmin
from kampusbank.ihm.presentation import (
    LigneHistorique,
    formater_date,
    formater_date_heure,
    formater_montant,
    formater_variation,
)
from kampusbank.ihm.vues.composants import Ecran, Formulaire, Tableau, creer_entete
from kampusbank.service import Statistiques


class EcranAdmin(Ecran):
    """Un onglet par grande fonction."""

    def __init__(self, parent: tk.Misc, controleur: ControleurAdmin, nom: str) -> None:
        super().__init__(parent)
        self._controleur = controleur
        creer_entete(self, "KampusBank – Administration", controleur.se_deconnecter).configure(
            text=nom
        )
        self._client_id: int | None = None
        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=16, pady=16)
        onglets.add(self._onglet_clients(onglets), text="Clients")
        onglets.add(self._onglet_comptes(onglets), text="Comptes")
        onglets.add(self._onglet_statistiques(onglets), text="Statistiques")
        onglets.bind("<<NotebookTabChanged>>", lambda _: self.effacer_message())

    # --- Construction des onglets -------------------------------------------
    def _onglet_clients(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        recherche = ttk.Frame(cadre)
        recherche.pack(fill="x", pady=(0, 12))
        self._criteres: list[tk.StringVar] = []
        for texte in ("Nom", "Email", "N° de compte"):
            ttk.Label(recherche, text=texte).pack(side="left", padx=(0, 4))
            variable = tk.StringVar(self)
            champ = ttk.Entry(recherche, textvariable=variable, width=18)
            champ.bind("<Return>", lambda _: self._rechercher())
            champ.pack(side="left", padx=(0, 12))
            self._criteres.append(variable)
        ttk.Button(
            recherche, text="Rechercher", style="Principal.TButton", command=self._rechercher
        ).pack(side="left")
        ttk.Button(recherche, text="Tout afficher", command=self._tout_afficher).pack(
            side="left", padx=8
        )

        corps = ttk.Frame(cadre)
        corps.pack(fill="both", expand=True)
        self._clients = Tableau(
            corps,
            [("Nom", 110), ("Prénom", 110), ("Email", 220)],
            au_choix=self._controleur.voir_client,
            hauteur=14,
        )
        self._clients.pack(side="left", fill="both", expand=True)

        fiche = ttk.Labelframe(corps, text="Fiche client", padding=12)
        fiche.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self._fiche = Formulaire(fiche, self._modifier, largeur=34)
        self._fiche.ajouter("nom", "Nom")
        self._fiche.ajouter("prenom", "Prénom")
        self._fiche.ajouter("email", "Email")
        self._fiche.ajouter("telephone", "Téléphone")
        self._fiche.ajouter("adresse", "Adresse")
        self._fiche.pack(fill="x")
        self._naissance = ttk.Label(fiche, style="Discret.TLabel")
        self._naissance.pack(anchor="w", pady=4)
        boutons = ttk.Frame(fiche)
        boutons.pack(fill="x", pady=8)
        ttk.Button(
            boutons, text="Enregistrer", style="Principal.TButton", command=self._modifier
        ).pack(side="left")
        ttk.Button(
            boutons,
            text="Supprimer le client",
            style="Danger.TButton",
            command=lambda: self._controleur.supprimer_client(self._client_id),
        ).pack(side="right")
        self._comptes_client = Tableau(
            fiche,
            [("Type", 100), ("IBAN", 260), ("Solde", 100)],
            colonnes_a_droite=["Solde"],
            hauteur=4,
        )
        self._comptes_client.pack(fill="both", expand=True)
        return cadre

    def _onglet_comptes(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        self._comptes = Tableau(
            cadre,
            [("Client", 160), ("Type", 130), ("IBAN", 290), ("Solde", 120), ("Statut", 80)],
            au_choix=self._controleur.voir_compte,
            colonnes_a_droite=["Solde"],
            hauteur=6,
        )
        self._comptes.pack(fill="both", expand=True)
        boutons = ttk.Frame(cadre)
        boutons.pack(fill="x", pady=10)
        ttk.Button(
            boutons,
            text="Bloquer",
            style="Danger.TButton",
            command=lambda: self._controleur.bloquer_compte(self._comptes.selection()),
        ).pack(side="left")
        ttk.Button(
            boutons,
            text="Débloquer",
            command=lambda: self._controleur.debloquer_compte(self._comptes.selection()),
        ).pack(side="left", padx=8)
        ttk.Button(
            boutons, text="Verser les intérêts annuels", command=self._controleur.verser_interets
        ).pack(side="left")
        ttk.Button(
            boutons,
            text="Annuler la dernière opération",
            style="Danger.TButton",
            command=lambda: self._controleur.annuler_derniere_operation(self._comptes.selection()),
        ).pack(side="right")
        ttk.Label(cadre, text="Historique du compte choisi", style="SousTitre.TLabel").pack(
            anchor="w", pady=(0, 6)
        )
        self._historique = Tableau(
            cadre,
            [("Date", 130), ("Type", 130), ("Libellé", 320), ("Montant", 120)],
            colonnes_a_droite=["Montant"],
            hauteur=6,
        )
        self._historique.pack(fill="both", expand=True)
        return cadre

    def _onglet_statistiques(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        self._chiffres: list[ttk.Label] = []
        titres = (
            "Clients",
            "Comptes",
            "Somme totale des dépôts\n(soldes de tous les comptes)",
            "Dépôts effectués\n(opérations de dépôt)",
        )
        for colonne, titre in enumerate(titres):
            cadre.columnconfigure(colonne, weight=1, uniform="chiffres")
            bloc = ttk.Labelframe(cadre, text=titre, padding=24)
            bloc.grid(row=0, column=colonne, sticky="nsew", padx=8)
            chiffre = ttk.Label(bloc, style="Chiffre.TLabel")
            chiffre.pack()
            self._chiffres.append(chiffre)
        return cadre

    # --- Saisies transmises au contrôleur -------------------------------------
    def _rechercher(self) -> None:
        self.effacer_message()
        nom, email, numero = (critere.get() for critere in self._criteres)
        self._controleur.rechercher(nom, email, numero)

    def _tout_afficher(self) -> None:
        for critere in self._criteres:
            critere.set("")
        self._rechercher()

    def _modifier(self) -> None:
        self._controleur.modifier_client(self._client_id, **self._fiche.valeurs())

    # --- Affichage demandé par le contrôleur (VueAdmin) -------------------------
    def afficher_clients(self, clients: Sequence[User]) -> None:
        """Affiche la liste des clients."""
        self._clients.remplir((c.id, (c.nom, c.prenom, c.email), "") for c in clients)

    def afficher_client(self, client: User, comptes: Sequence[CompteBancaire]) -> None:
        """Affiche la fiche d'un client et ses comptes."""
        self._client_id = client.id
        self._fiche.remplir(
            nom=client.nom,
            prenom=client.prenom,
            email=client.email,
            telephone=client.telephone,
            adresse=client.adresse,
        )
        self._naissance.configure(text=f"Né(e) le {formater_date(client.date_naissance)}")
        self._comptes_client.remplir(
            (
                c.id,
                (c.libelle_type, c.iban, formater_montant(c.solde)),
                "alerte" if c.est_bloque else "",
            )
            for c in comptes
        )

    def effacer_client(self) -> None:
        """Vide la fiche client."""
        self._client_id = None
        self._clients.choisir(None)
        self._fiche.vider()
        self._naissance.configure(text="")
        self._comptes_client.remplir([])

    def afficher_comptes(
        self, comptes: Sequence[CompteBancaire], proprietaires: dict[int, str]
    ) -> None:
        """Affiche tous les comptes, avec le nom de leur propriétaire."""
        self._comptes.remplir(
            (
                c.id,
                (
                    proprietaires.get(c.proprietaire_id, "—"),
                    c.libelle_type,
                    c.iban,
                    formater_montant(c.solde),
                    "Bloqué" if c.est_bloque else "Actif",
                ),
                "alerte" if c.est_bloque else "",
            )
            for c in comptes
        )

    def afficher_historique(self, lignes: Sequence[LigneHistorique]) -> None:
        """Affiche l'historique du compte choisi."""
        self._historique.remplir(
            (
                numero,
                (
                    formater_date_heure(ligne.transaction.date),
                    ligne.libelle_type,
                    ligne.transaction.libelle,
                    formater_variation(ligne.variation),
                ),
                "positif" if ligne.variation > 0 else "",
            )
            for numero, ligne in enumerate(lignes)
        )

    def afficher_statistiques(self, statistiques: Statistiques) -> None:
        """Affiche les trois chiffres globaux."""
        textes = (
            str(statistiques.nb_clients),
            str(statistiques.nb_comptes),
            formater_montant(statistiques.total_depots),
            formater_montant(statistiques.montant_depose),
        )
        for etiquette, texte in zip(self._chiffres, textes, strict=True):
            etiquette.configure(text=texte)
