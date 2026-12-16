"""Mise en forme des données pour l'affichage, sans tkinter (donc facile à tester)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from kampusbank.domaine import CompteBancaire, Transaction, TypeTransaction
from kampusbank.domaine.exceptions import ChampObligatoireError, ValidationError

LIBELLES_TRANSACTION: dict[TypeTransaction, str] = {
    TypeTransaction.DEPOT: "Dépôt",
    TypeTransaction.RETRAIT: "Retrait",
    TypeTransaction.VIREMENT_EMIS: "Virement émis",
    TypeTransaction.VIREMENT_RECU: "Virement reçu",
    TypeTransaction.ANNULATION: "Annulation",
    TypeTransaction.INTERETS: "Intérêts",
}


# --- Montants et dates ------------------------------------------------------
def formater_montant(montant: Decimal) -> str:
    """1234.5 devient « 1 234,50 € »."""
    return f"{montant:,.2f}".replace(",", " ").replace(".", ",") + " €"


def total_soldes(comptes: Sequence[CompteBancaire]) -> Decimal:
    """Somme des soldes, pour la carte « Solde total » du tableau de bord."""
    return sum((compte.solde for compte in comptes), Decimal("0.00"))


def formater_variation(montant: Decimal) -> str:
    """Comme formater_montant, avec un « + » devant les entrées d'argent."""
    return ("+" if montant > 0 else "") + formater_montant(montant)


def formater_date(valeur: date) -> str:
    """Date au format JJ/MM/AAAA."""
    return valeur.strftime("%d/%m/%Y")


def formater_date_heure(valeur: datetime) -> str:
    """Date et heure au format JJ/MM/AAAA HH:MM."""
    return valeur.strftime("%d/%m/%Y %H:%M")


def lire_date(texte: str, nom_champ: str) -> date:
    """Convertit une saisie JJ/MM/AAAA, ou lève une ValidationError."""
    if not texte.strip():
        raise ChampObligatoireError(f"Le champ « {nom_champ} » est obligatoire.")
    try:
        return datetime.strptime(texte.strip(), "%d/%m/%Y").date()
    except ValueError:
        raise ValidationError(
            f"Le champ « {nom_champ} » doit être une date au format JJ/MM/AAAA."
        ) from None


def lire_date_facultative(texte: str, nom_champ: str) -> date | None:
    """Comme lire_date, mais un champ vide donne None (pas de filtre)."""
    return lire_date(texte, nom_champ) if texte.strip() else None


# --- Historique -------------------------------------------------------------
@dataclass(frozen=True)
class LigneHistorique:
    """Une ligne du tableau : l'effet d'une transaction sur un compte."""

    transaction: Transaction
    compte: CompteBancaire
    variation: Decimal

    @property
    def libelle_type(self) -> str:
        """Nom du type de transaction pour l'affichage."""
        return LIBELLES_TRANSACTION[self.transaction.type]


@dataclass(frozen=True)
class PointSolde:
    """Solde d'un compte juste après une opération (un point du graphique)."""

    date: datetime
    solde: Decimal


def variation(transaction: Transaction, compte_id: int) -> Decimal:
    """Effet de la transaction sur le solde du compte : positif, négatif ou nul.

    Un virement produit deux transactions (RG11) qui citent toutes les deux les
    deux comptes : EMIS ne compte que pour la source, RECU que pour le destinataire.
    """
    total = Decimal("0.00")
    if (
        transaction.compte_source_id == compte_id
        and transaction.type is not TypeTransaction.VIREMENT_RECU
    ):
        total -= transaction.montant
    if (
        transaction.compte_destinataire_id == compte_id
        and transaction.type is not TypeTransaction.VIREMENT_EMIS
    ):
        total += transaction.montant
    return total


def lignes_historique(
    transactions: Sequence[Transaction], comptes: Sequence[CompteBancaire]
) -> list[LigneHistorique]:
    """Lignes à afficher pour ces comptes, de la plus récente à la plus ancienne."""
    lignes = []
    for transaction in sorted(transactions, key=lambda t: (t.date, t.id), reverse=True):
        for compte in comptes:
            effet = variation(transaction, compte.id)
            if effet:
                lignes.append(LigneHistorique(transaction, compte, effet))
    return lignes


def evolution_solde(
    compte: CompteBancaire, transactions: Sequence[Transaction]
) -> list[PointSolde]:
    """Reconstitue le solde après chaque opération, dans l'ordre chronologique.

    On part du solde actuel et on remonte le temps en retirant chaque variation.
    transactions doit être l'historique complet du compte, sans filtre.
    """
    solde = compte.solde
    points = []
    for ligne in lignes_historique(transactions, [compte]):
        points.append(PointSolde(ligne.transaction.date, solde))
        solde -= ligne.variation
    points.append(PointSolde(compte.date_creation, solde))
    points.reverse()
    return points
