"""Graphique de l'évolution du solde, dessiné avec un simple tk.Canvas."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Sequence

from kampusbank.ihm.presentation import PointSolde, formater_date, formater_montant
from kampusbank.ihm.vues import theme

# Marges en pixels pour un écran à 100 % (voir theme.echelle)
MARGE_GAUCHE = 90
MARGE_DROITE = 20
MARGE_HAUT = 16
MARGE_BAS = 28


class GraphiqueSolde(tk.Canvas):
    """Courbe en escalier : le solde reste constant entre deux opérations."""

    def __init__(self, parent: tk.Misc, hauteur: int = 170) -> None:
        self._echelle = theme.echelle(parent)
        super().__init__(
            parent,
            height=round(hauteur * self._echelle),
            background=theme.BLANC,
            highlightthickness=1,
            highlightbackground=theme.BORDURE,
        )
        self._points: list[PointSolde] = []
        self.bind("<Configure>", lambda _: self._dessiner())

    def afficher(self, points: Sequence[PointSolde]) -> None:
        """Remplace la courbe affichée."""
        self._points = list(points)
        self._dessiner()

    def _dessiner(self) -> None:
        self.delete("all")
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        if len(self._points) < 2:
            message = (
                "Aucune opération sur ce compte." if self._points else "Sélectionnez un compte."
            )
            self.create_text(largeur / 2, hauteur / 2, text=message, fill=theme.GRIS)
            return

        gauche, droite = MARGE_GAUCHE * self._echelle, largeur - MARGE_DROITE * self._echelle
        haut, bas = MARGE_HAUT * self._echelle, hauteur - MARGE_BAS * self._echelle
        y_dates = bas + MARGE_BAS * self._echelle / 2
        maximum = max(float(point.solde) for point in self._points) or 1.0
        debut, fin = self._points[0].date, self._points[-1].date
        duree = (fin - debut).total_seconds() or 1.0

        # Axe vertical : 0, la moitié et le maximum.
        plus_haut = max(point.solde for point in self._points)
        for part, montant in ((0.0, plus_haut * 0), (0.5, plus_haut / 2), (1.0, plus_haut)):
            y = bas - part * (bas - haut)
            self.create_line(gauche, y, droite, y, fill=theme.BLEU_CLAIR)
            self.create_text(
                gauche - 8, y, text=formater_montant(montant), anchor="e", fill=theme.GRIS
            )
        self.create_text(gauche, y_dates, text=formater_date(debut), anchor="w", fill=theme.GRIS)
        self.create_text(droite, y_dates, text=formater_date(fin), anchor="e", fill=theme.GRIS)

        # Courbe : un palier horizontal, puis un saut vertical à chaque opération.
        ligne: list[float] = []
        for point in self._points:
            x = gauche + (point.date - debut).total_seconds() / duree * (droite - gauche)
            y = bas - float(point.solde) / maximum * (bas - haut)
            if ligne:
                ligne += [x, ligne[-1]]
            ligne += [x, y]
        surface = [gauche, bas, *ligne, ligne[-2], bas]
        self.create_polygon(surface, fill=theme.BLEU_CLAIR, outline="")
        self.create_line(ligne, fill=theme.BLEU, width=2)
        x, y = ligne[-2], ligne[-1]
        self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=theme.BLEU, outline=theme.BLANC)
