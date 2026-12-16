"""Espace client (O2) : tableau de bord, opérations, historique, profil."""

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
)
from kampusbank.ihm.vues.composants import Ecran, Formulaire, ListeChoix, Tableau, creer_entete
from kampusbank.ihm.vues.graphique import GraphiqueSolde


class EcranClient(Ecran):
    """Un onglet par grande fonction."""

    def __init__(self, parent: tk.Misc, controleur: ControleurClient) -> None:
        super().__init__(parent)
        self._controleur = controleur
        self._nom = creer_entete(self, "KampusBank", controleur.se_deconnecter)
        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=16, pady=16)
        onglets.add(self._onglet_comptes(onglets), text="Tableau de bord")
        onglets.add(self._onglet_operations(onglets), text="Opérations")
        onglets.add(self._onglet_historique(onglets), text="Historique")
        onglets.add(self._onglet_profil(onglets), text="Mon profil")
        onglets.bind("<<NotebookTabChanged>>", lambda _: self.effacer_message())

    # --- Construction des onglets -------------------------------------------
    def _onglet_comptes(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        self._infos = ttk.Label(cadre, style="Discret.TLabel")
        self._infos.pack(anchor="w")

        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(12, 6))
        ttk.Label(barre, text="Mes comptes", style="SousTitre.TLabel").pack(side="left")
        ttk.Button(
            barre,
            text="Supprimer le compte",
            style="Danger.TButton",
            command=lambda: self._controleur.supprimer_compte(self._comptes.selection()),
        ).pack(side="right")
        ttk.Button(
            barre,
            text="Ouvrir",
            style="Principal.TButton",
            command=lambda: self._controleur.ouvrir_compte(self._types.valeur()),
        ).pack(side="right", padx=8)
        self._types: ListeChoix[str] = ListeChoix(barre, largeur=18)
        self._types.pack(side="right")
        ttk.Label(barre, text="Nouveau compte :").pack(side="right", padx=8)

        self._comptes = Tableau(
            cadre,
            [("Type", 140), ("IBAN", 300), ("Solde", 120), ("Statut", 90)],
            au_choix=self._controleur.voir_compte,
            colonnes_a_droite=["Solde"],
            hauteur=5,
        )
        self._comptes.pack(fill="both", expand=True)

        self._detail = ttk.Label(cadre)
        self._detail.pack(anchor="w", pady=(12, 6))
        self._graphique = GraphiqueSolde(cadre)
        self._graphique.pack(fill="x")
        return cadre

    def _onglet_operations(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        for colonne in (0, 1):
            cadre.columnconfigure(colonne, weight=1, uniform="operations")

        self._depot, self._compte_depot = self._bloc_operation(
            cadre, (0, 0), "Dépôt", "Compte", "Déposer", self._deposer
        )
        self._retrait, self._compte_retrait = self._bloc_operation(
            cadre, (0, 1), "Retrait", "Compte", "Retirer", self._retirer
        )

        self._virement, self._source_interne = self._bloc_operation(
            cadre,
            (1, 0),
            "Virement entre mes comptes",
            "Depuis",
            "Virer",
            self._virer,
            self._ajouter_vers,
        )
        self._virement_iban, self._source_externe = self._bloc_operation(
            cadre,
            (1, 1),
            "Virement vers un autre client",
            "Depuis",
            "Virer",
            self._virer_par_iban,
            lambda formulaire: formulaire.ajouter("iban", "IBAN du destinataire"),
        )
        return cadre

    def _bloc_operation(
        self,
        parent: tk.Misc,
        position: tuple[int, int],
        titre: str,
        texte_compte: str,
        texte_bouton: str,
        valider: Callable[[], None],
        ajouter_destinataire: Callable[[Formulaire], None] | None = None,
    ) -> tuple[Formulaire, ListeChoix[int]]:
        """Cadre avec un compte, un montant, un libellé et un bouton, en (ligne, colonne)."""
        bloc = ttk.Labelframe(parent, text=titre, padding=12)
        bloc.grid(row=position[0], column=position[1], sticky="nsew", padx=8, pady=8)
        formulaire = Formulaire(bloc, valider, largeur=24)
        compte: ListeChoix[int] = ListeChoix(formulaire)
        formulaire.ajouter_ligne(texte_compte, compte)
        if ajouter_destinataire is not None:
            ajouter_destinataire(formulaire)
        formulaire.ajouter("montant", "Montant (€)")
        formulaire.ajouter("libelle", "Libellé (facultatif)")
        formulaire.pack(fill="x")
        ttk.Button(bloc, text=texte_bouton, style="Principal.TButton", command=valider).pack(
            side="bottom", anchor="e", pady=(8, 0)
        )
        return formulaire, compte

    def _ajouter_vers(self, formulaire: Formulaire) -> None:
        self._destination: ListeChoix[int] = ListeChoix(formulaire)
        formulaire.ajouter_ligne("Vers", self._destination)

    def _onglet_historique(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        filtres = ttk.Frame(cadre)
        filtres.pack(fill="x", pady=(0, 12))
        self._filtre_compte: ListeChoix[int | None] = ListeChoix(filtres, largeur=26)
        self._filtre_compte.definir([(None, "Tous les comptes")])
        self._filtre_compte.pack(side="left")
        self._filtre_type: ListeChoix[TypeTransaction | None] = ListeChoix(filtres, largeur=16)
        self._filtre_type.definir([(None, "Tous les types"), *LIBELLES_TRANSACTION.items()])
        self._filtre_type.pack(side="left", padx=8)
        self._debut = self._champ_date(filtres, "Du")
        self._fin = self._champ_date(filtres, "au")
        ttk.Button(
            filtres, text="Filtrer", style="Principal.TButton", command=self._filtrer
        ).pack(side="left", padx=8)
        ttk.Button(filtres, text="Effacer", command=self._effacer_filtres).pack(side="left")
        ttk.Button(filtres, text="Exporter en CSV", command=self._controleur.exporter_csv).pack(
            side="right"
        )
        self._historique = Tableau(
            cadre,
            [("Date", 130), ("Compte", 240), ("Type", 120), ("Libellé", 220), ("Montant", 120)],
            colonnes_a_droite=["Montant"],
            hauteur=14,
        )
        self._historique.pack(fill="both", expand=True)
        return cadre

    def _champ_date(self, parent: tk.Misc, texte: str) -> tk.StringVar:
        ttk.Label(parent, text=texte).pack(side="left", padx=4)
        variable = tk.StringVar(self)
        champ = ttk.Entry(parent, textvariable=variable, width=11)
        champ.bind("<Return>", lambda _: self._filtrer())
        champ.pack(side="left")
        return variable

    def _onglet_profil(self, parent: tk.Misc) -> ttk.Frame:
        cadre = ttk.Frame(parent, padding=16)
        ttk.Label(cadre, text="Mes informations", style="SousTitre.TLabel").pack(anchor="w")
        self._profil = Formulaire(cadre, self._enregistrer_profil, largeur=44)
        self._profil.ajouter("nom", "Nom")
        self._profil.ajouter("prenom", "Prénom")
        self._profil.ajouter("email", "Email")
        self._profil.ajouter("telephone", "Téléphone")
        self._profil.ajouter("adresse", "Adresse")
        self._profil.ajouter("mot_de_passe", "Nouveau mot de passe", masque=True)
        self._profil.ajouter("confirmation", "Confirmer le mot de passe", masque=True)
        self._profil.pack(anchor="w", pady=8)
        ttk.Label(
            cadre,
            text="Laissez le mot de passe vide pour ne pas le changer.",
            style="Discret.TLabel",
        ).pack(anchor="w")
        ttk.Button(
            cadre, text="Enregistrer", style="Principal.TButton", command=self._enregistrer_profil
        ).pack(anchor="w", pady=12)
        return cadre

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
        self._infos.configure(
            text=f"{user.nom_complet}  ·  {user.email}  ·  {user.telephone}  ·  {user.adresse}"
            f"  ·  né(e) le {formater_date(user.date_naissance)}"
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
        """Met à jour le tableau et toutes les listes déroulantes de comptes."""
        self._comptes.remplir(
            (
                c.id,
                (
                    c.libelle_type,
                    c.iban,
                    formater_montant(c.solde),
                    "Bloqué" if c.est_bloque else "Actif",
                ),
                "alerte" if c.est_bloque else "",
            )
            for c in comptes
        )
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
        self._detail.configure(
            text=f"{compte.libelle_type}  ·  {compte.iban}  ·  solde "
            f"{formater_montant(compte.solde)}  ·  ouvert le {formater_date(compte.date_creation)}"
        )
        self._graphique.afficher(points)

    def effacer_detail(self) -> None:
        """Vide le détail et la sélection."""
        self._comptes.choisir(None)
        self._detail.configure(text="")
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
