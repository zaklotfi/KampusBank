"""Composants réutilisés par tous les écrans : menu, cartes, formulaires, tableaux.

Uniquement de l'affichage : aucune règle de gestion ici (EC8).
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Iterable, Sequence
from tkinter import messagebox, ttk
from typing import Literal

from kampusbank.ihm.vues import theme


class Ecran(ttk.Frame):
    """Base des écrans : un bandeau de message et les questions oui/non."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self._bandeau = ttk.Label(self, anchor="w")
        # Cadre où s'affiche le bandeau ; un écran avec menu y met sa zone de contenu.
        self._zone_message: tk.Misc = self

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
        premiers = self._zone_message.pack_slaves()
        if self._bandeau not in premiers:
            # avant les autres widgets : le bandeau garde sa place si la fenêtre est petite
            if premiers:
                self._bandeau.pack(
                    in_=self._zone_message, side="bottom", fill="x", before=premiers[0]
                )
            else:
                self._bandeau.pack(in_=self._zone_message, side="bottom", fill="x")
        self._bandeau.lift()


class Navigation(ttk.Frame):
    """Menu latéral marine à gauche, page choisie à droite.

    Chaque page a un titre, un sous-titre et un corps que l'écran remplit.
    """

    def __init__(
        self,
        parent: tk.Misc,
        espace: str,
        se_deconnecter: Callable[[], None],
        au_changement: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._au_changement = au_changement
        self._boutons: list[ttk.Button] = []
        self._pages: list[ttk.Frame] = []

        menu = ttk.Frame(self, style="Menu.TFrame", width=round(230 * theme.echelle(self)))
        menu.pack(side="left", fill="y")
        menu.pack_propagate(False)
        ttk.Label(menu, text="KampusBank", style="MenuLogo.TLabel").pack(
            anchor="w", padx=22, pady=(26, 0)
        )
        ttk.Label(menu, text=espace, style="MenuDiscret.TLabel").pack(
            anchor="w", padx=22, pady=(0, 26)
        )
        self._entrees = ttk.Frame(menu, style="Menu.TFrame")
        self._entrees.pack(fill="x")

        pied = ttk.Frame(menu, style="Menu.TFrame", padding=(22, 18))
        pied.pack(side="bottom", fill="x")
        ttk.Label(pied, text="Connecté(e) en tant que", style="MenuDiscret.TLabel").pack(
            anchor="w"
        )
        self.nom = ttk.Label(pied, style="MenuNom.TLabel", wraplength=190)
        self.nom.pack(anchor="w", pady=(2, 12))
        ttk.Button(
            pied, text="Se déconnecter", style="Deconnexion.TButton", command=se_deconnecter
        ).pack(fill="x")

        self.contenu = ttk.Frame(self, padding=(32, 26, 32, 20))
        self.contenu.pack(side="left", fill="both", expand=True)

    def ajouter_page(self, titre: str, sous_titre: str = "") -> ttk.Frame:
        """Ajoute une entrée au menu et renvoie le corps (vide) de sa page."""
        numero = len(self._pages)
        page = ttk.Frame(self.contenu)
        ttk.Label(page, text=titre, style="Titre.TLabel").pack(anchor="w")
        if sous_titre:
            ttk.Label(page, text=sous_titre, style="Discret.TLabel").pack(anchor="w", pady=(2, 0))
        corps = ttk.Frame(page)
        corps.pack(fill="both", expand=True, pady=(20, 0))
        bouton = ttk.Button(
            self._entrees, text=titre, style="Menu.TButton", command=lambda: self.afficher(numero)
        )
        bouton.pack(fill="x")
        self._pages.append(page)
        self._boutons.append(bouton)
        if numero == 0:
            self.afficher(0)
        return corps

    def afficher(self, numero: int) -> None:
        """Montre une page et met son entrée du menu en valeur."""
        for page in self._pages:
            page.pack_forget()
        self._pages[numero].pack(fill="both", expand=True)
        for indice, bouton in enumerate(self._boutons):
            bouton.configure(style="MenuActif.TButton" if indice == numero else "Menu.TButton")
        if self._au_changement is not None:
            self._au_changement()


def carte(parent: tk.Misc, titre: str = "", padding: int = 20) -> ttk.Frame:
    """Carte blanche bordée, avec un titre facultatif ; renvoie la zone intérieure."""
    cadre = ttk.Frame(parent, style="Carte.TFrame", padding=padding)
    if titre:
        ttk.Label(cadre, text=titre, style="CarteTitre.TLabel").pack(anchor="w", pady=(0, 12))
    return cadre


class Formulaire(ttk.Frame):
    """Colonne de champs de texte, désignés par une clé.

    La touche Entrée, dans n'importe quel champ, déclenche valider.
    sur_carte=True (par défaut) pour un fond blanc, posé dans une carte.
    """

    def __init__(
        self,
        parent: tk.Misc,
        valider: Callable[[], None],
        largeur: int = 32,
        sur_carte: bool = True,
        etiquettes_au_dessus: bool = False,
    ) -> None:
        super().__init__(parent, style="Blanc.TFrame" if sur_carte else "TFrame")
        self._valider = valider
        self._largeur = largeur
        self._style_etiquette = "Carte.TLabel" if sur_carte else "TLabel"
        self._au_dessus = etiquettes_au_dessus
        self._variables: dict[str, tk.StringVar] = {}
        self._champs: dict[str, ttk.Entry] = {}
        self.columnconfigure(0 if etiquettes_au_dessus else 1, weight=1)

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
        etiquette = ttk.Label(self, text=texte, style=self._style_etiquette)
        if self._au_dessus:
            etiquette.configure(foreground=theme.GRIS)
            etiquette.grid(row=ligne, column=0, sticky="w", pady=(8, 2))
            widget.grid(row=ligne + 1, column=0, sticky="ew")
        else:
            etiquette.grid(row=ligne, column=0, sticky="w", padx=(0, 14), pady=5)
            widget.grid(row=ligne, column=1, sticky="ew", pady=5)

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
    """Tableau bordé avec barre de défilement ; chaque ligne porte un identifiant entier.

    Une ligne sur deux est légèrement grisée pour faciliter la lecture.
    """

    def __init__(
        self,
        parent: tk.Misc,
        colonnes: Sequence[tuple[str, int]],
        au_choix: Callable[[int], None] | None = None,
        colonnes_a_droite: Sequence[str] = (),
        hauteur: int = 8,
    ) -> None:
        super().__init__(parent, style="Carte.TFrame", padding=1)
        titres = [titre for titre, _ in colonnes]
        agrandir = theme.echelle(self)
        self._arbre = ttk.Treeview(
            self, columns=titres, show="headings", selectmode="browse", height=hauteur
        )
        for titre, largeur_base in colonnes:
            largeur = round(largeur_base * agrandir)
            cote: Literal["e", "w"] = "e" if titre in colonnes_a_droite else "w"
            self._arbre.heading(titre, text=titre.upper(), anchor=cote)
            self._arbre.column(titre, width=largeur, minwidth=40, anchor=cote)
        self._arbre.tag_configure("pair", background=theme.LIGNE_PAIRE)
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
        for rang, (identifiant, textes, etiquette) in enumerate(lignes):
            etiquettes = (etiquette, "pair") if rang % 2 else (etiquette,)
            self._arbre.insert(
                "", "end", iid=str(identifiant), values=tuple(textes), tags=etiquettes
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
