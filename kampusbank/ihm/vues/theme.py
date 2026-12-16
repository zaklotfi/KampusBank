"""Thème unique de l'application : toutes les couleurs, polices et styles sont ici.

Les vues n'écrivent jamais une couleur en dur : elles utilisent ces constantes
ou un style ttk défini dans appliquer_theme. Changer l'apparence de toute
l'application, c'est modifier ce seul fichier.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font, ttk

# --- Couleurs -----------------------------------------------------------------
MARINE = "#0F2A4A"  # menu latéral et panneau de connexion
MARINE_SURVOL = "#1B3B63"
MARINE_TEXTE = "#B7C6DA"  # texte discret sur fond marine
BLEU = "#1D4ED8"  # couleur d'action principale
BLEU_SURVOL = "#1E40AF"
BLEU_CLAIR = "#E0E9FB"
FOND = "#F1F5F9"
BLANC = "#FFFFFF"
TEXTE = "#0F172A"
GRIS = "#64748B"
BORDURE = "#E2E8F0"
ROUGE = "#B91C1C"
ROUGE_CLAIR = "#FDECEC"
VERT = "#15803D"
VERT_CLAIR = "#E7F6EC"
AMBRE = "#B45309"
LIGNE_PAIRE = "#F8FAFC"

# Couleur d'accent des cartes (comptes, statistiques), prises dans l'ordre.
ACCENTS = (BLEU, VERT, "#7C3AED", AMBRE, "#0E7490")

# --- Polices ------------------------------------------------------------------
# Remplacées par appliquer_theme selon le système (Segoe UI sous Windows,
# police système du Mac sous macOS, sinon la police par défaut de Tk).
POLICE = "TkDefaultFont"
TAILLE = 10


def echelle(widget: tk.Misc) -> float:
    """Agrandissement de l'écran : 1.0 pour 100 %, 1.5 pour 150 %...

    Les polices suivent ce réglage toutes seules, pas les tailles en pixels.
    """
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def police(ecart: int = 0, gras: bool = False) -> tuple[str, int, str]:
    """Police du thème, plus grande (ou plus petite) de ecart points."""
    return (POLICE, TAILLE + ecart, "bold" if gras else "normal")


def _choisir_police(racine: tk.Tk) -> tuple[str, int]:
    """Police lisible et disponible sur le système, avec sa taille de base."""
    if "Segoe UI" in font.families(root=racine):
        return "Segoe UI", 10
    defaut = str(font.nametofont("TkDefaultFont", root=racine).actual("family"))
    # Sous macOS, Tk compte 72 points par pouce : la même taille paraît plus petite.
    return defaut, 12 if racine.tk.call("tk", "windowingsystem") == "aqua" else 10


def appliquer_theme(racine: tk.Tk) -> None:
    """Configure les polices et les styles ttk de toute l'application."""
    global POLICE, TAILLE
    POLICE, TAILLE = _choisir_police(racine)
    racine.configure(background=FOND)
    for nom in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        font.nametofont(nom, root=racine).configure(family=POLICE, size=TAILLE)
    font.nametofont("TkHeadingFont", root=racine).configure(
        family=POLICE, size=TAILLE, weight="bold"
    )

    style = ttk.Style(racine)
    style.theme_use("clam")
    style.configure(
        ".",
        background=FOND,
        foreground=TEXTE,
        bordercolor=BORDURE,
        lightcolor=BORDURE,
        darkcolor=BORDURE,
        focuscolor=BLEU,
        font=police(),
    )
    _textes(style)
    _cartes(style)
    _boutons(style)
    _champs(style)
    _menu(style)
    _tableaux(style, racine)


def _textes(style: ttk.Style) -> None:
    """Titres, textes discrets et bandeaux de message."""
    style.configure("Titre.TLabel", font=police(7, gras=True), foreground=TEXTE)
    style.configure("SousTitre.TLabel", font=police(2, gras=True), foreground=TEXTE)
    style.configure("Discret.TLabel", foreground=GRIS)
    style.configure("Erreur.TLabel", background=ROUGE_CLAIR, foreground=ROUGE, padding=(16, 10))
    style.configure("Succes.TLabel", background=VERT_CLAIR, foreground=VERT, padding=(16, 10))


def _cartes(style: ttk.Style) -> None:
    """Cartes blanches bordées, et les textes qui y sont posés."""
    style.configure("Carte.TFrame", background=BLANC, relief="solid", borderwidth=1)
    style.configure("Blanc.TFrame", background=BLANC)
    style.configure(
        "Choisie.TFrame", background=BLANC, relief="solid", borderwidth=2, bordercolor=BLEU
    )
    style.configure("Carte.TLabel", background=BLANC)
    style.configure("CarteTitre.TLabel", background=BLANC, font=police(1, gras=True))
    style.configure("CarteDiscret.TLabel", background=BLANC, foreground=GRIS, font=police(-1))
    style.configure("CarteMontant.TLabel", background=BLANC, font=police(5, gras=True))
    style.configure("CarteChiffre.TLabel", background=BLANC, font=police(10, gras=True))
    for nom, fond, texte in (("Actif", VERT_CLAIR, VERT), ("Bloque", ROUGE_CLAIR, ROUGE)):
        style.configure(
            f"{nom}.TLabel",
            background=fond,
            foreground=texte,
            font=police(-2, gras=True),
            padding=(8, 2),
        )
    # Carte mise en avant : le solde total du client.
    style.configure("Vedette.TFrame", background=BLEU, relief="flat")
    style.configure("Vedette.TLabel", background=BLEU, foreground=BLANC, font=police(2, gras=True))
    style.configure(
        "VedetteDiscret.TLabel", background=BLEU, foreground=BLEU_CLAIR, font=police(-1)
    )
    style.configure(
        "VedetteMontant.TLabel", background=BLEU, foreground=BLANC, font=police(6, gras=True)
    )


def _boutons(style: ttk.Style) -> None:
    """Bouton normal (blanc), principal (bleu) et dangereux (texte rouge)."""
    style.configure(
        "TButton",
        background=BLANC,
        foreground=TEXTE,
        bordercolor=BORDURE,
        lightcolor=BLANC,
        darkcolor=BLANC,
        padding=(14, 7),
        focusthickness=0,
    )
    style.map("TButton", background=[("pressed", BLEU_CLAIR), ("active", FOND)])
    style.configure(
        "Principal.TButton",
        background=BLEU,
        foreground=BLANC,
        bordercolor=BLEU,
        lightcolor=BLEU,
        darkcolor=BLEU,
        font=police(gras=True),
    )
    style.map(
        "Principal.TButton",
        background=[("pressed", BLEU_SURVOL), ("active", BLEU_SURVOL)],
        bordercolor=[("active", BLEU_SURVOL)],
        lightcolor=[("active", BLEU_SURVOL)],
        darkcolor=[("active", BLEU_SURVOL)],
    )
    style.configure("Danger.TButton", foreground=ROUGE)
    style.map("Danger.TButton", background=[("active", ROUGE_CLAIR)])


def _champs(style: ttk.Style) -> None:
    """Champs de saisie et listes déroulantes, bordure bleue quand ils sont actifs."""
    for nom in ("TEntry", "TCombobox"):
        style.configure(
            nom,
            fieldbackground=BLANC,
            background=BLANC,
            bordercolor=BORDURE,
            lightcolor=BORDURE,
            darkcolor=BORDURE,
            padding=(8, 6),
            arrowcolor=GRIS,
        )
        style.map(
            nom,
            bordercolor=[("focus", BLEU)],
            lightcolor=[("focus", BLEU)],
            darkcolor=[("focus", BLEU)],
        )
    style.map("TCombobox", fieldbackground=[("readonly", BLANC)])


def _menu(style: ttk.Style) -> None:
    """Menu latéral marine (composants.Navigation) et panneau de l'écran de connexion."""
    style.configure("Menu.TFrame", background=MARINE)
    style.configure(
        "MenuLogo.TLabel", background=MARINE, foreground=BLANC, font=police(5, gras=True)
    )
    style.configure(
        "MenuDiscret.TLabel", background=MARINE, foreground=MARINE_TEXTE, font=police(-1)
    )
    style.configure("MenuNom.TLabel", background=MARINE, foreground=BLANC, font=police(gras=True))
    for nom, fond, texte in (
        ("Menu.TButton", MARINE, MARINE_TEXTE),
        ("MenuActif.TButton", MARINE_SURVOL, BLANC),
    ):
        style.configure(
            nom,
            background=fond,
            foreground=texte,
            bordercolor=fond,
            lightcolor=fond,
            darkcolor=fond,
            anchor="w",
            padding=(22, 10),
            font=police(gras=nom == "MenuActif.TButton"),
        )
        style.map(
            nom,
            background=[("active", MARINE_SURVOL)],
            foreground=[("active", BLANC)],
            bordercolor=[("active", MARINE_SURVOL)],
            lightcolor=[("active", MARINE_SURVOL)],
            darkcolor=[("active", MARINE_SURVOL)],
        )
    style.configure(
        "Deconnexion.TButton",
        background=MARINE,
        foreground=MARINE_TEXTE,
        bordercolor=MARINE_TEXTE,
        lightcolor=MARINE,
        darkcolor=MARINE,
        padding=(14, 7),
    )
    style.map(
        "Deconnexion.TButton",
        background=[("active", MARINE_SURVOL)],
        foreground=[("active", BLANC)],
    )
    style.configure("Marque.TFrame", background=MARINE)
    style.configure(
        "MarqueTitre.TLabel", background=MARINE, foreground=BLANC, font=police(16, gras=True)
    )
    style.configure(
        "MarqueSlogan.TLabel", background=MARINE, foreground=MARINE_TEXTE, font=police(3)
    )
    style.configure("MarquePoint.TLabel", background=MARINE, foreground=BLANC)
    style.configure(
        "MarquePied.TLabel", background=MARINE, foreground=MARINE_TEXTE, font=police(-2)
    )


def _tableaux(style: ttk.Style, racine: tk.Tk) -> None:
    """Tableaux aérés, en-têtes discrets, ligne choisie en bleu clair."""
    hauteur_ligne = font.nametofont("TkDefaultFont", root=racine).metrics("linespace") + 16
    style.configure(
        "Treeview",
        background=BLANC,
        fieldbackground=BLANC,
        foreground=TEXTE,
        rowheight=hauteur_ligne,
        bordercolor=BORDURE,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background=LIGNE_PAIRE,
        foreground=GRIS,
        font=police(-1, gras=True),
        relief="flat",
        padding=(8, 8),
        bordercolor=BORDURE,
        lightcolor=LIGNE_PAIRE,
        darkcolor=BORDURE,
    )
    style.map("Treeview.Heading", background=[("active", BLEU_CLAIR)])
    style.map("Treeview", background=[("selected", BLEU_CLAIR)], foreground=[("selected", TEXTE)])
    style.configure(
        "Vertical.TScrollbar",
        background=FOND,
        troughcolor=BLANC,
        bordercolor=BLANC,
        lightcolor=FOND,
        darkcolor=FOND,
        arrowcolor=GRIS,
    )
