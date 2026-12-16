"""Export du relevé de compte en CSV."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

from kampusbank.ihm.presentation import LigneHistorique, formater_date_heure

ENTETES = ["Date", "Compte", "IBAN", "Type", "Libellé", "Montant"]


def ecrire_releve(chemin: Path, lignes: Sequence[LigneHistorique]) -> None:
    """Écrit les lignes dans un CSV lisible par Excel en français.

    Séparateur « ; », virgule décimale, et UTF-8 avec BOM pour les accents.
    """
    with chemin.open("w", encoding="utf-8-sig", newline="") as fichier:
        sortie = csv.writer(fichier, delimiter=";")
        sortie.writerow(ENTETES)
        for ligne in lignes:
            sortie.writerow(
                [
                    formater_date_heure(ligne.transaction.date),
                    ligne.compte.libelle_type,
                    ligne.compte.iban,
                    ligne.libelle_type,
                    _texte_sans_formule(ligne.transaction.libelle),
                    f"{ligne.variation:.2f}".replace(".", ","),
                ]
            )


def _texte_sans_formule(texte: str) -> str:
    """Empêche Excel d'exécuter un libellé comme une formule.

    Le libellé d'un virement reçu est écrit par un autre client : s'il commence
    par « = », Excel le calculerait. Une apostrophe devant le garde en texte.
    """
    return f"'{texte}" if texte.startswith(("=", "+", "-", "@", "\t", "\r")) else texte
