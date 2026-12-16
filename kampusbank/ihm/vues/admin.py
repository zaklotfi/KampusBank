"""Espace administrateur (O4) : clients, comptes, statistiques.

Même organisation que l'espace client : un menu à gauche, une page à droite.
"""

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
from kampusbank.ihm.vues import theme
from kampusbank.ihm.vues.composants import Ecran, Formulaire, Navigation, Tableau, carte
from kampusbank.service import Statistiques

# (titre, explication) de chaque carte de la page Statistiques
CHIFFRES = (
    ("Clients", "inscrits à la banque"),
    ("Comptes", "tous types confondus"),
    ("Somme totale des dépôts", "soldes de tous les comptes"),
    ("Dépôts effectués", "opérations de dépôt, hors annulations"),
)


class EcranAdmin(Ecran):
    """Espace administrateur : un menu latéral et trois pages."""

    def __init__(self, parent: tk.Misc, controleur: ControleurAdmin, nom: str) -> None:
        super().__init__(parent)
        self._controleur = controleur
        navigation = Navigation(
            self, "Administration", controleur.se_deconnecter, au_changement=self.effacer_message
        )
        navigation.pack(fill="both", expand=True)
        navigation.nom.configure(text=nom)
        self._zone_message = navigation.contenu
        self._client_id: int | None = None
        self._page_statistiques(
            navigation.ajouter_page("Statistiques", "Vue d'ensemble de la banque.")
        )
        self._page_clients(
            navigation.ajouter_page("Clients", "Rechercher, consulter et modifier les clients.")
        )
        self._page_comptes(
            navigation.ajouter_page(
                "Comptes", "Bloquer, consulter l'historique, annuler, verser les intérêts."
            )
        )

    # --- Construction des pages -----------------------------------------------
    def _page_clients(self, corps: ttk.Frame) -> None:
        recherche = carte(corps, padding=14)
        recherche.pack(fill="x", pady=(0, 14))
        self._criteres: list[tk.StringVar] = []
        for texte in ("Nom", "Email", "N° de compte"):
            ttk.Label(recherche, text=texte, style="Carte.TLabel").pack(side="left", padx=(0, 6))
            variable = tk.StringVar(self)
            champ = ttk.Entry(recherche, textvariable=variable, width=13)
            champ.bind("<Return>", lambda _: self._rechercher())
            champ.pack(side="left", padx=(0, 14))
            self._criteres.append(variable)
        ttk.Button(
            recherche, text="Rechercher", style="Principal.TButton", command=self._rechercher
        ).pack(side="left")
        ttk.Button(recherche, text="Tout afficher", command=self._tout_afficher).pack(
            side="left", padx=8
        )

        bas = ttk.Frame(corps)
        bas.pack(fill="both", expand=True)
        bas.columnconfigure(0, weight=5, uniform="clients")
        bas.columnconfigure(1, weight=6, uniform="clients")
        bas.rowconfigure(0, weight=1)
        self._clients = Tableau(
            bas,
            [("Nom", 110), ("Prénom", 110), ("Email", 220)],
            au_choix=self._controleur.voir_client,
            hauteur=14,
        )
        self._clients.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        fiche = carte(bas, "Fiche client")
        fiche.grid(row=0, column=1, sticky="nsew")
        self._naissance = ttk.Label(
            fiche, text="Choisissez un client dans la liste.", style="CarteDiscret.TLabel"
        )
        self._naissance.pack(anchor="w", pady=(0, 8))
        self._fiche = Formulaire(fiche, self._modifier, largeur=30)
        self._fiche.ajouter("nom", "Nom")
        self._fiche.ajouter("prenom", "Prénom")
        self._fiche.ajouter("email", "Email")
        self._fiche.ajouter("telephone", "Téléphone")
        self._fiche.ajouter("adresse", "Adresse")
        self._fiche.pack(fill="x")
        boutons = ttk.Frame(fiche, style="Blanc.TFrame")
        boutons.pack(fill="x", pady=12)
        ttk.Button(
            boutons, text="Enregistrer", style="Principal.TButton", command=self._modifier
        ).pack(side="left")
        ttk.Button(
            boutons,
            text="Supprimer le client",
            style="Danger.TButton",
            command=lambda: self._controleur.supprimer_client(self._client_id),
        ).pack(side="right")
        ttk.Label(fiche, text="Ses comptes", style="CarteTitre.TLabel").pack(anchor="w", pady=(4, 8))
        self._comptes_client = Tableau(
            fiche,
            [("Type", 110), ("IBAN", 250), ("Solde", 110)],
            colonnes_a_droite=["Solde"],
            hauteur=3,
        )
        self._comptes_client.pack(fill="both", expand=True)

    def _page_comptes(self, corps: ttk.Frame) -> None:
        boutons = ttk.Frame(corps)
        boutons.pack(fill="x", pady=(0, 12))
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
            boutons,
            text="Annuler la dernière opération",
            style="Danger.TButton",
            command=lambda: self._controleur.annuler_derniere_operation(self._comptes.selection()),
        ).pack(side="left")
        ttk.Button(
            boutons,
            text="Verser les intérêts annuels",
            style="Principal.TButton",
            command=self._controleur.verser_interets,
        ).pack(side="right")
        self._comptes = Tableau(
            corps,
            [("Client", 150), ("Type", 125), ("IBAN", 345), ("Solde", 110), ("Statut", 75)],
            au_choix=self._controleur.voir_compte,
            colonnes_a_droite=["Solde"],
            hauteur=7,
        )
        self._comptes.pack(fill="both", expand=True)
        ttk.Label(corps, text="Historique du compte choisi", style="SousTitre.TLabel").pack(
            anchor="w", pady=(18, 8)
        )
        self._historique = Tableau(
            corps,
            [("Date", 140), ("Type", 130), ("Libellé", 330), ("Montant", 120)],
            colonnes_a_droite=["Montant"],
            hauteur=6,
        )
        self._historique.pack(fill="both", expand=True)

    def _page_statistiques(self, corps: ttk.Frame) -> None:
        cartes = ttk.Frame(corps)
        cartes.pack(fill="x")
        self._chiffres: list[ttk.Label] = []
        for colonne in (0, 1):
            cartes.columnconfigure(colonne, weight=1, uniform="chiffres")
        for rang, (titre, explication) in enumerate(CHIFFRES):
            ligne, colonne = divmod(rang, 2)
            cadre = ttk.Frame(cartes, style="Carte.TFrame")
            cadre.grid(
                row=ligne,
                column=colonne,
                sticky="nsew",
                padx=(0, 14) if colonne == 0 else (0, 0),
                pady=(0, 14),
            )
            accent = theme.ACCENTS[rang % len(theme.ACCENTS)]
            tk.Frame(cadre, background=accent, height=5).pack(fill="x")
            interieur = ttk.Frame(cadre, style="Blanc.TFrame", padding=(20, 18, 20, 22))
            interieur.pack(fill="both", expand=True)
            ttk.Label(interieur, text=titre, style="CarteTitre.TLabel").pack(anchor="w")
            ttk.Label(interieur, text=explication, style="CarteDiscret.TLabel").pack(anchor="w")
            chiffre = ttk.Label(interieur, style="CarteChiffre.TLabel", foreground=accent)
            chiffre.pack(anchor="w", pady=(18, 0))
            self._chiffres.append(chiffre)
        note = carte(corps, "À propos des deux sommes", padding=18)
        note.pack(fill="x", pady=(4, 0))
        texte = ttk.Label(
            note,
            text=(
                "« Somme totale des dépôts » : l'argent que les clients ont confié à la banque, "
                "c'est-à-dire la somme des soldes. « Dépôts effectués » : le total des opérations "
                "de dépôt, sans celles qu'un administrateur a annulées. Le cahier des charges "
                "permet les deux lectures : nous affichons les deux."
            ),
            style="CarteDiscret.TLabel",
            justify="left",
        )
        texte.pack(fill="x")
        # Le texte revient à la ligne selon la largeur réelle de la carte.
        texte.bind("<Configure>", lambda e: texte.configure(wraplength=max(e.width - 8, 100)))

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
        self._naissance.configure(
            text=f"{client.nom_complet}  ·  né(e) le {formater_date(client.date_naissance)}"
        )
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
        self._naissance.configure(text="Choisissez un client dans la liste.")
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
        """Affiche les quatre chiffres globaux."""
        textes = (
            str(statistiques.nb_clients),
            str(statistiques.nb_comptes),
            formater_montant(statistiques.total_depots),
            formater_montant(statistiques.montant_depose),
        )
        for etiquette, texte in zip(self._chiffres, textes, strict=True):
            etiquette.configure(text=texte)
