"""Composants réutilisés par tous les écrans."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Iterable, Sequence
from tkinter import messagebox, ttk

from kampusbank.ihm.vues import theme


class Ecran(ttk.Frame):
    """Base des écrans : un bandeau de message et les questions oui/non."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self._bandeau = ttk.Label(self, anchor="w")

    def afficher_erreur(self, message: str) -> None:
        """Montre un message d'erreur en rouge, en bas de l'écran."""
        self._montrer(message, "Erreur.TLabel")

    def afficher_succes(self, message: str) -> None:
        """Montre un message de réussite en vert, en bas de l'écran."""
        self._montrer(message, "Succes.TLabel")

    def effacer_message(self) -> None:
        """Cache le bandeau."""
        self._bandeau.pack_forget()

    def confirmer(self, titre: str, question: str) -> bool:
        """Pose une question oui/non dans une fenêtre."""
        return messagebox.askyesno(titre, question, parent=self, default="no", icon="warning")

    def _montrer(self, message: str, style: str) -> None:
        self._bandeau.configure(text=message, style=style)
        premiers = self.pack_slaves()
        if self._bandeau not in premiers:
            # avant les autres widgets : le bandeau garde sa place si la fenêtre est petite
            if premiers:
                self._bandeau.pack(side="bottom", fill="x", before=premiers[0])
            else:
                self._bandeau.pack(side="bottom", fill="x")


class Formulaire(ttk.Frame):
    """Colonne de champs de texte, désignés par une clé.

    La touche Entrée, dans n'importe quel champ, déclenche valider.
    """

    def __init__(self, parent: tk.Misc, valider: Callable[[], None], largeur: int = 32) -> None:
        super().__init__(parent)
        self._valider = valider
        self._largeur = largeur
        self._variables: dict[str, tk.StringVar] = {}
        self._champs: dict[str, ttk.Entry] = {}
        self.columnconfigure(1, weight=1)

    def ajouter(self, cle: str, texte: str, masque: bool = False) -> None:
        """Ajoute un champ. masque=True pour un mot de passe."""
        variable = tk.StringVar(self)
        champ = ttk.Entry(
            self, textvariable=variable, width=self._largeur, show="•" if masque else ""
        )
        champ.bind("<Return>", lambda _: self._valider())
        self.ajouter_ligne(texte, champ)
        self._variables[cle] = variable
        self._champs[cle] = champ

    def ajouter_ligne(self, texte: str, widget: tk.Widget) -> None:
        """Ajoute un widget quelconque (créé avec ce formulaire pour parent)."""
        ligne = self.grid_size()[1]
        ttk.Label(self, text=texte).grid(row=ligne, column=0, sticky="w", padx=(0, 12), pady=4)
        widget.grid(row=ligne, column=1, sticky="ew", pady=4)

    def valeur(self, cle: str) -> str:
        """Texte saisi dans un champ."""
        return self._variables[cle].get()

    def valeurs(self) -> dict[str, str]:
        """Tous les textes saisis, par clé."""
        return {cle: variable.get() for cle, variable in self._variables.items()}

    def remplir(self, **valeurs: str) -> None:
        """Écrit des valeurs dans les champs donnés."""
        for cle, valeur in valeurs.items():
            self._variables[cle].set(valeur)

    def vider(self) -> None:
        """Vide tous les champs."""
        for variable in self._variables.values():
            variable.set("")

    def placer_curseur(self, cle: str) -> None:
        """Met le curseur dans un champ."""
        self._champs[cle].focus_set()


class ListeChoix[T](ttk.Combobox):
    """Liste déroulante qui associe un libellé affiché à une valeur."""

    def __init__(self, parent: tk.Misc, largeur: int = 30) -> None:
        super().__init__(parent, state="readonly", width=largeur)
        self._valeurs: list[T] = []

    def definir(self, choix: Iterable[tuple[T, str]]) -> None:
        """Remplace les choix, en gardant la valeur choisie si elle existe encore."""
        ancienne = self.valeur()
        paires = list(choix)
        self._valeurs = [valeur for valeur, _ in paires]
        self.configure(values=[libelle for _, libelle in paires])
        if ancienne in self._valeurs:
            self.current(self._valeurs.index(ancienne))
        elif self._valeurs:
            self.current(0)
        else:
            self.set("")

    def valeur(self) -> T | None:
        """Valeur choisie, ou None si la liste est vide."""
        position = self.current()
        return self._valeurs[position] if 0 <= position < len(self._valeurs) else None


class Tableau(ttk.Frame):
    """Tableau avec barre de défilement ; chaque ligne porte un identifiant entier."""

    def __init__(
        self,
        parent: tk.Misc,
        colonnes: Sequence[tuple[str, int]],
        au_choix: Callable[[int], None] | None = None,
        colonnes_a_droite: Sequence[str] = (),
        hauteur: int = 8,
    ) -> None:
        super().__init__(parent)
        titres = [titre for titre, _ in colonnes]
        agrandir = theme.echelle(self)
        self._arbre = ttk.Treeview(
            self, columns=titres, show="headings", selectmode="browse", height=hauteur
        )
        for titre, largeur_base in colonnes:
            largeur = round(largeur_base * agrandir)
            if titre in colonnes_a_droite:
                self._arbre.heading(titre, text=titre, anchor="e")
                self._arbre.column(titre, width=largeur, minwidth=40, anchor="e")
            else:
                self._arbre.heading(titre, text=titre, anchor="w")
                self._arbre.column(titre, width=largeur, minwidth=40, anchor="w")
        self._arbre.tag_configure("alerte", foreground=theme.ROUGE)
        self._arbre.tag_configure("positif", foreground=theme.VERT)
        barre = ttk.Scrollbar(self, orient="vertical", command=self._arbre.yview)
        self._arbre.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        self._arbre.pack(side="left", fill="both", expand=True)
        self._au_choix = au_choix
        self._arbre.bind("<<TreeviewSelect>>", lambda _: self._choisir())

    def remplir(self, lignes: Iterable[tuple[int, Sequence[str], str]]) -> None:
        """Remplace le contenu par des lignes (identifiant, textes, étiquette de couleur).

        La ligne choisie le reste si elle est encore présente.
        """
        ancienne = self.selection()
        self._arbre.delete(*self._arbre.get_children())
        for identifiant, textes, etiquette in lignes:
            self._arbre.insert(
                "", "end", iid=str(identifiant), values=tuple(textes), tags=(etiquette,)
            )
        if ancienne is not None and self._arbre.exists(str(ancienne)):
            self._arbre.selection_set(str(ancienne))

    def selection(self) -> int | None:
        """Identifiant de la ligne choisie, ou None."""
        choisies = self._arbre.selection()
        return int(choisies[0]) if choisies else None

    def choisir(self, identifiant: int | None) -> None:
        """Choisit une ligne, ou aucune avec None."""
        self._arbre.selection_set(() if identifiant is None else (str(identifiant),))

    def _choisir(self) -> None:
        identifiant = self.selection()
        if identifiant is not None and self._au_choix is not None:
            self._au_choix(identifiant)


def creer_entete(parent: tk.Misc, titre: str, se_deconnecter: Callable[[], None]) -> ttk.Label:
    """Barre bleue du haut. Renvoie l'étiquette du nom, à remplir ensuite."""
    barre = ttk.Frame(parent, style="Entete.TFrame", padding=(20, 12))
    barre.pack(fill="x")
    ttk.Label(barre, text=titre, style="Entete.TLabel").pack(side="left")
    ttk.Button(barre, text="Se déconnecter", command=se_deconnecter).pack(side="right")
    nom = ttk.Label(barre, style="Entete.TLabel", font=(theme.POLICE, 10))
    nom.pack(side="right", padx=16)
    return nom
