"""Thème unique de l'application : toutes les couleurs et polices sont ici."""

from __future__ import annotations

import tkinter as tk
from tkinter import font, ttk

BLEU = "#0B3D6E"
BLEU_SURVOL = "#14568F"
BLEU_CLAIR = "#E3ECF7"
FOND = "#F4F7FB"
BLANC = "#FFFFFF"
TEXTE = "#1F2933"
GRIS = "#5B6774"
BORDURE = "#C9D3DF"
ROUGE = "#B3261E"
ROUGE_CLAIR = "#FCE8E6"
VERT = "#1B6E3C"
VERT_CLAIR = "#E4F4EA"

POLICE = "Segoe UI"


def echelle(widget: tk.Misc) -> float:
    """Agrandissement de l'écran : 1.0 pour 100 %, 1.5 pour 150 %...

    Les polices suivent ce réglage toutes seules, pas les tailles en pixels.
    """
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def appliquer_theme(racine: tk.Tk) -> None:
    """Configure les styles ttk pour toute l'application."""
    racine.configure(background=FOND)
    for nom in ("TkDefaultFont", "TkTextFont", "TkHeadingFont"):
        font.nametofont(nom, root=racine).configure(family=POLICE, size=10)

    style = ttk.Style(racine)
    style.theme_use("clam")
    style.configure(
        ".", background=FOND, foreground=TEXTE, bordercolor=BORDURE, focuscolor=BLEU_SURVOL
    )

    style.configure("Titre.TLabel", font=(POLICE, 18, "bold"), foreground=BLEU)
    style.configure("SousTitre.TLabel", font=(POLICE, 12, "bold"), foreground=BLEU)
    style.configure("Discret.TLabel", foreground=GRIS)
    style.configure("Chiffre.TLabel", font=(POLICE, 24, "bold"), foreground=BLEU)
    style.configure("Entete.TFrame", background=BLEU)
    style.configure(
        "Entete.TLabel", background=BLEU, foreground=BLANC, font=(POLICE, 14, "bold")
    )
    style.configure("Erreur.TLabel", background=ROUGE_CLAIR, foreground=ROUGE, padding=8)
    style.configure("Succes.TLabel", background=VERT_CLAIR, foreground=VERT, padding=8)

    style.configure("TButton", background=BLANC, padding=(12, 6))
    style.map("TButton", background=[("active", BLEU_CLAIR)])
    style.configure("Principal.TButton", background=BLEU, foreground=BLANC)
    style.map("Principal.TButton", background=[("active", BLEU_SURVOL)])
    style.configure("Danger.TButton", foreground=ROUGE)
    style.map("Danger.TButton", background=[("active", ROUGE_CLAIR)])

    style.configure("TEntry", fieldbackground=BLANC, padding=5)
    style.configure("TCombobox", fieldbackground=BLANC, background=BLANC, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", BLANC)])
    style.configure("TLabelframe", background=FOND)
    style.configure(
        "TLabelframe.Label", background=FOND, foreground=BLEU, font=(POLICE, 10, "bold")
    )

    style.configure("TNotebook", background=FOND, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), background=BLEU_CLAIR, foreground=BLEU)
    style.map(
        "TNotebook.Tab", background=[("selected", BLANC)], padding=[("selected", (16, 8))]
    )

    hauteur_ligne = font.nametofont("TkDefaultFont", root=racine).metrics("linespace") + 10
    style.configure("Treeview", background=BLANC, fieldbackground=BLANC, rowheight=hauteur_ligne)
    style.configure(
        "Treeview.Heading", background=BLEU_CLAIR, foreground=BLEU, font=(POLICE, 10, "bold")
    )
    style.map("Treeview", background=[("selected", BLEU)], foreground=[("selected", BLANC)])
