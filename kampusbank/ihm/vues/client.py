"""Espace client (O2) : tableau de bord, opérations, historique, profil.

Un menu à gauche, une page à droite. La vue affiche et transmet les saisies
au contrôleur ; elle ne contient aucune règle de gestion (EC8).
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Sequence
from pathlib import Path
from tkinter import filedialog, ttk

from kampusbank.domaine import CompteBancaire, TypeTransaction, User
from kampusbank.ihm.controleurs import ControleurClient
from kampusbank.ihm.presentation import (
    LIBELLES_TRANSACTION,
    LigneHistorique,
    PointSolde,
    formater_date,
    formater_date_heure,
    formater_montant,
    formater_variation,
    total_soldes,
)
from kampusbank.ihm.vues.composants import (
    Ecran,
    Formulaire,
    ListeChoix,
    Navigation,
    Tableau,
    carte,
)
from kampusbank.ihm.vues.graphique import GraphiqueSolde
from kampusbank.service.operation_service import MONTANT_MINIMUM, RETRAIT_MAXIMUM

CARTES_PAR_LIGNE = 4


class CartesComptes(ttk.Frame):
    """Le solde total puis une carte cliquable par compte.

    Se comporte comme un tableau pour le contrôleur : selection() et choisir().
    """

    def __init__(self, parent: tk.Misc, au_choix: Callable[[int], None]) -> None:
        super().__init__(parent)
        self._au_choix = au_choix
        self._choisi: int | None = None
        self._cartes: dict[int, ttk.Frame] = {}
        for colonne in range(CARTES_PAR_LIGNE):
            self.columnconfigure(colonne, weight=1, uniform="cartes")

    def remplir(self, comptes: Sequence[CompteBancaire]) -> None:
        """Redessine les cartes ; le compte choisi le reste s'il existe encore."""
        for enfant in self.winfo_children():
            enfant.destroy()
        self._cartes.clear()
        self._carte_total(comptes)
        for rang, compte in enumerate(comptes, start=1):
            self._carte_compte(compte, rang)
        if self._choisi not in self._cartes:
            self._choisi = None
        self._surligner()

    def selection(self) -> int | None:
        """Identifiant du compte choisi, ou None."""
        return self._choisi

    def choisir(self, identifiant: int | None) -> None:
        """Choisit un compte (sans prévenir le contrôleur), ou aucun avec None."""
        self._choisi = identifiant
        self._surligner()

    def _placer(self, widget: tk.Widget, rang: int) -> None:
        ligne, colonne = divmod(rang, CARTES_PAR_LIGNE)
        widget.grid(row=ligne, column=colonne, sticky="nsew", padx=(0, 14), pady=(0, 14))

    def _carte_total(self, comptes: Sequence[CompteBancaire]) -> None:
        cadre = ttk.Frame(self, style="Vedette.TFrame", padding=20)
        self._placer(cadre, 0)
        ttk.Label(cadre, text="Solde total", style="VedetteDiscret.TLabel").pack(anchor="w")
        ttk.Label(
            cadre, text=formater_montant(total_soldes(comptes)), style="VedetteMontant.TLabel"
        ).pack(anchor="w", pady=(6, 4))
        nombre = len(comptes)
        ttk.Label(
            cadre,
            text=f"{nombre} compte{'s' if nombre > 1 else ''}",
            style="VedetteDiscret.TLabel",
        ).pack(anchor="w")

    def _carte_compte(self, compte: CompteBancaire, rang: int) -> None:
        cadre = carte(self, padding=18)
        self._placer(cadre, rang)
        ttk.Label(cadre, text=compte.libelle_type, style="CarteTitre.TLabel").pack(anchor="w")
        ligne = ttk.Frame(cadre, style="Blanc.TFrame")
        ligne.pack(fill="x", pady=(4, 12))
        ttk.Label(ligne, text=f"…{compte.iban[-8:]}", style="CarteDiscret.TLabel").pack(
            side="left"
        )
        ttk.Label(
            ligne,
            text="Bloqué" if compte.est_bloque else "Actif",
            style="Bloque.TLabel" if compte.est_bloque else "Actif.TLabel",
        ).pack(side="right")
        ttk.Label(cadre, text=formater_montant(compte.solde), style="CarteMontant.TLabel").pack(
            anchor="w"
        )
        self._cartes[compte.id] = cadre
        identifiant = compte.id

        def cliquer(_: tk.Event[tk.Misc]) -> None:
            self._cliquer(identifiant)

        for widget in (cadre, *_descendants(cadre)):
            widget.bind("<Button-1>", cliquer)
            widget["cursor"] = "hand2"

    def _cliquer(self, identifiant: int) -> None:
        self.choisir(identifiant)
        self._au_choix(identifiant)

    def _surligner(self) -> None:
        """Bordure bleue autour de la carte choisie."""
        for identifiant, cadre in self._cartes.items():
            choisi = identifiant == self._choisi
            cadre.configure(style="Choisie.TFrame" if choisi else "Carte.TFrame")


def _descendants(widget: tk.Misc) -> list[tk.Misc]:
    """Tous les widgets contenus dans widget, à toute profondeur."""
    resultat: list[tk.Misc] = []
    for enfant in widget.winfo_children():
        resultat += [enfant, *_descendants(enfant)]
    return resultat


class EcranClient(Ecran):
    """Espace client : un menu latéral et quatre pages."""

    def __init__(self, parent: tk.Misc, controleur: ControleurClient) -> None:
        super().__init__(parent)
        self._controleur = controleur
        navigation = Navigation(
            self, "Espace client", controleur.se_deconnecter, au_changement=self.effacer_message
        )
        navigation.pack(fill="both", expand=True)
        self._zone_message = navigation.contenu
        self._nom = navigation.nom
        self._page_comptes(navigation.ajouter_page("Tableau de bord"))
        self._page_operations(
            navigation.ajouter_page("Opérations", "Déposer, retirer ou virer de l'argent.")
        )
        self._page_historique(
            navigation.ajouter_page("Historique", "Toutes vos opérations, de la plus récente.")
        )
        self._page_profil(
            navigation.ajouter_page("Mon profil", "Vos informations personnelles.")
        )

    # --- Construction des pages -----------------------------------------------
    def _page_comptes(self, corps: ttk.Frame) -> None:
        self._accueil = ttk.Label(corps, style="Discret.TLabel")
        self._accueil.pack(anchor="w", pady=(0, 16))
        self._comptes = CartesComptes(corps, au_choix=self._controleur.voir_compte)
        self._comptes.pack(fill="x")

        barre = ttk.Frame(corps)
        barre.pack(fill="x", pady=(4, 14))
        ttk.Label(barre, text="Nouveau compte", style="SousTitre.TLabel").pack(side="left")
        self._types: ListeChoix[str] = ListeChoix(barre, largeur=18)
        self._types.pack(side="left", padx=(16, 8))
        ttk.Button(
            barre,
            text="Ouvrir",
            style="Principal.TButton",
            command=lambda: self._controleur.ouvrir_compte(self._types.valeur()),
        ).pack(side="left")
        ttk.Button(
            barre,
            text="Supprimer le compte choisi",
            style="Danger.TButton",
            command=lambda: self._controleur.supprimer_compte(self._comptes.selection()),
        ).pack(side="right")

        detail = carte(corps)
        detail.pack(fill="both", expand=True)
        self._detail_titre = ttk.Label(detail, text="Évolution du solde", style="CarteTitre.TLabel")
        self._detail_titre.pack(anchor="w")
        self._detail = ttk.Label(
            detail, text="Cliquez sur un compte pour voir son évolution.", style="CarteDiscret.TLabel"
        )
        self._detail.pack(anchor="w", pady=(2, 12))
        self._graphique = GraphiqueSolde(detail)
        self._graphique.pack(fill="both", expand=True)

    def _page_operations(self, corps: ttk.Frame) -> None:
        for colonne in (0, 1):
            corps.columnconfigure(colonne, weight=1, uniform="operations")
        minimum = formater_montant(MONTANT_MINIMUM)
        self._depot, self._compte_depot = self._bloc_operation(
            corps, (0, 0), "Dépôt", f"Minimum {minimum}.", "Compte", "Déposer", self._deposer
        )
        self._retrait, self._compte_retrait = self._bloc_operation(
            corps,
            (0, 1),
            "Retrait",
            f"De {minimum} à {formater_montant(RETRAIT_MAXIMUM)} par retrait.",
            "Compte",
            "Retirer",
            self._retirer,
        )
        self._virement, self._source_interne = self._bloc_operation(
            corps,
            (1, 0),
            "Virement entre mes comptes",
            "Débit et crédit ensemble, ou rien.",
            "Depuis",
            "Virer",
            self._virer,
            self._ajouter_vers,
        )
        self._virement_iban, self._source_externe = self._bloc_operation(
            corps,
            (1, 1),
            "Virement vers un autre client",
            "Le destinataire est désigné par son IBAN.",
            "Depuis",
            "Virer",
            self._virer_par_iban,
            lambda formulaire: formulaire.ajouter("iban", "IBAN"),
        )

    def _bloc_operation(
        self,
        parent: tk.Misc,
        position: tuple[int, int],
        titre: str,
        aide: str,
        texte_compte: str,
        texte_bouton: str,
        valider: Callable[[], None],
        ajouter_destinataire: Callable[[Formulaire], None] | None = None,
    ) -> tuple[Formulaire, ListeChoix[int]]:
        """Carte avec un compte, un montant, un libellé et un bouton, en (ligne, colonne)."""
        bloc = carte(parent)
        bloc.grid(
            row=position[0],
            column=position[1],
            sticky="nsew",
            padx=(0 if position[1] == 0 else 8, 0 if position[1] == 1 else 8),
            pady=(0, 16),
        )
        ttk.Label(bloc, text=titre, style="CarteTitre.TLabel").pack(anchor="w")
        ttk.Label(bloc, text=aide, style="CarteDiscret.TLabel").pack(anchor="w", pady=(2, 12))
        formulaire = Formulaire(bloc, valider, largeur=22)
        compte: ListeChoix[int] = ListeChoix(formulaire)
        formulaire.ajouter_ligne(texte_compte, compte)
        if ajouter_destinataire is not None:
            ajouter_destinataire(formulaire)
        formulaire.ajouter("montant", "Montant (€)")
        formulaire.ajouter("libelle", "Libellé")
        formulaire.pack(fill="x")
        ttk.Button(bloc, text=texte_bouton, style="Principal.TButton", command=valider).pack(
            side="bottom", anchor="e", pady=(12, 0)
        )
        return formulaire, compte

    def _ajouter_vers(self, formulaire: Formulaire) -> None:
        self._destination: ListeChoix[int] = ListeChoix(formulaire)
        formulaire.ajouter_ligne("Vers", self._destination)

    def _page_historique(self, corps: ttk.Frame) -> None:
        filtres = carte(corps, padding=14)
        filtres.pack(fill="x", pady=(0, 14))
        self._filtre_compte: ListeChoix[int | None] = ListeChoix(filtres, largeur=24)
        self._filtre_compte.definir([(None, "Tous les comptes")])
        self._filtre_compte.pack(side="left")
        self._filtre_type: ListeChoix[TypeTransaction | None] = ListeChoix(filtres, largeur=15)
        self._filtre_type.definir([(None, "Tous les types"), *LIBELLES_TRANSACTION.items()])
        self._filtre_type.pack(side="left", padx=8)
        self._debut = self._champ_date(filtres, "Du")
        self._fin = self._champ_date(filtres, "au")
        ttk.Button(
            filtres, text="Filtrer", style="Principal.TButton", command=self._filtrer
        ).pack(side="left", padx=(10, 6))
        ttk.Button(filtres, text="Effacer", command=self._effacer_filtres).pack(side="left")
        ttk.Button(filtres, text="Exporter en CSV", command=self._controleur.exporter_csv).pack(
            side="right"
        )
        self._historique = Tableau(
            corps,
            [("Date", 140), ("Compte", 220), ("Type", 120), ("Libellé", 230), ("Montant", 120)],
            colonnes_a_droite=["Montant"],
            hauteur=14,
        )
        self._historique.pack(fill="both", expand=True)

    def _champ_date(self, parent: tk.Misc, texte: str) -> tk.StringVar:
        ttk.Label(parent, text=texte, style="Carte.TLabel").pack(side="left", padx=(8, 4))
        variable = tk.StringVar(self)
        champ = ttk.Entry(parent, textvariable=variable, width=11)
        champ.bind("<Return>", lambda _: self._filtrer())
        champ.pack(side="left")
        return variable

    def _page_profil(self, corps: ttk.Frame) -> None:
        fiche = carte(corps, "Mes informations", padding=24)
        fiche.pack(anchor="nw")
        self._infos = ttk.Label(fiche, style="CarteDiscret.TLabel")
        self._infos.pack(anchor="w", pady=(0, 14))
        self._profil = Formulaire(fiche, self._enregistrer_profil, largeur=40)
        self._profil.ajouter("nom", "Nom")
        self._profil.ajouter("prenom", "Prénom")
        self._profil.ajouter("email", "Email")
        self._profil.ajouter("telephone", "Téléphone")
        self._profil.ajouter("adresse", "Adresse")
        self._profil.ajouter("mot_de_passe", "Nouveau mot de passe", masque=True)
        self._profil.ajouter("confirmation", "Confirmation", masque=True)
        self._profil.pack(anchor="w")
        ttk.Label(
            fiche,
            text="Laissez le mot de passe vide pour ne pas le changer.",
            style="CarteDiscret.TLabel",
        ).pack(anchor="w", pady=(8, 0))
        ttk.Button(
            fiche, text="Enregistrer", style="Principal.TButton", command=self._enregistrer_profil
        ).pack(anchor="e", pady=(16, 0))

    # --- Saisies transmises au contrôleur -------------------------------------
    def _deposer(self) -> None:
        self._controleur.deposer(self._compte_depot.valeur(), **self._depot.valeurs())

    def _retirer(self) -> None:
        self._controleur.retirer(self._compte_retrait.valeur(), **self._retrait.valeurs())

    def _virer(self) -> None:
        self._controleur.virer(
            self._source_interne.valeur(), self._destination.valeur(), **self._virement.valeurs()
        )

    def _virer_par_iban(self) -> None:
        self._controleur.virer_par_iban(
            self._source_externe.valeur(), **self._virement_iban.valeurs()
        )

    def _filtrer(self) -> None:
        self.effacer_message()
        self._controleur.filtrer_historique(
            self._filtre_compte.valeur(),
            self._filtre_type.valeur(),
            self._debut.get(),
            self._fin.get(),
        )

    def _effacer_filtres(self) -> None:
        self._reinitialiser_filtres()
        self._filtrer()

    def _enregistrer_profil(self) -> None:
        self._controleur.modifier_profil(**self._profil.valeurs())

    # --- Affichage demandé par le contrôleur (VueClient) ------------------------
    def afficher_profil(self, user: User) -> None:
        """Affiche les informations personnelles."""
        self._nom.configure(text=user.nom_complet)
        self._accueil.configure(text=f"Bonjour {user.prenom}, voici où en sont vos comptes.")
        self._infos.configure(
            text=f"{user.email}  ·  {user.telephone}  ·  né(e) le "
            f"{formater_date(user.date_naissance)}"
        )
        self._profil.vider()
        self._profil.remplir(
            nom=user.nom,
            prenom=user.prenom,
            email=user.email,
            telephone=user.telephone,
            adresse=user.adresse,
        )

    def afficher_types_compte(self, types: dict[str, str]) -> None:
        """Remplit la liste des types : un nouveau type y apparaît tout seul (EC2)."""
        self._types.definir(types.items())

    def afficher_comptes(self, comptes: Sequence[CompteBancaire]) -> None:
        """Met à jour les cartes et toutes les listes déroulantes de comptes."""
        self._comptes.remplir(comptes)
        choix = [(c.id, _resume(c)) for c in comptes]
        for liste in (
            self._compte_depot,
            self._compte_retrait,
            self._source_interne,
            self._destination,
            self._source_externe,
        ):
            liste.definir(choix)
        noms = [(c.id, f"{c.libelle_type} …{c.iban[-8:]}") for c in comptes]
        self._filtre_compte.definir([(None, "Tous les comptes"), *noms])

    def afficher_detail(self, compte: CompteBancaire, points: Sequence[PointSolde]) -> None:
        """Affiche le compte choisi et la courbe de son solde."""
        self._comptes.choisir(compte.id)
        self._detail_titre.configure(
            text=f"{compte.libelle_type}  ·  {formater_montant(compte.solde)}"
        )
        self._detail.configure(
            text=f"{compte.iban}  ·  ouvert le {formater_date(compte.date_creation)}"
            "  ·  évolution du solde"
        )
        self._graphique.afficher(points)

    def effacer_detail(self) -> None:
        """Vide le détail et la sélection."""
        self._comptes.choisir(None)
        self._detail_titre.configure(text="Évolution du solde")
        self._detail.configure(text="Cliquez sur un compte pour voir son évolution.")
        self._graphique.afficher([])

    def afficher_historique(self, lignes: Sequence[LigneHistorique]) -> None:
        """Affiche les lignes d'historique."""
        self._historique.remplir(
            (
                numero,
                (
                    formater_date_heure(ligne.transaction.date),
                    f"{ligne.compte.libelle_type} …{ligne.compte.iban[-8:]}",
                    ligne.libelle_type,
                    ligne.transaction.libelle,
                    formater_variation(ligne.variation),
                ),
                "positif" if ligne.variation > 0 else "",
            )
            for numero, ligne in enumerate(lignes)
        )

    def vider_operations(self) -> None:
        """Vide les saisies, et les filtres car l'historique complet est réaffiché."""
        for formulaire in (self._depot, self._retrait, self._virement, self._virement_iban):
            formulaire.vider()
        self._reinitialiser_filtres()

    def demander_fichier_csv(self) -> Path | None:
        """Ouvre la fenêtre « Enregistrer sous »."""
        chemin = filedialog.asksaveasfilename(
            parent=self,
            title="Enregistrer le relevé",
            defaultextension=".csv",
            initialfile="releve_kampusbank.csv",
            filetypes=[("Fichier CSV", "*.csv")],
        )
        return Path(chemin) if chemin else None

    def _reinitialiser_filtres(self) -> None:
        self._filtre_compte.current(0)
        self._filtre_type.current(0)
        self._debut.set("")
        self._fin.set("")


def _resume(compte: CompteBancaire) -> str:
    """Texte court pour les listes déroulantes."""
    return f"{compte.libelle_type} …{compte.iban[-8:]} ({formater_montant(compte.solde)})"

