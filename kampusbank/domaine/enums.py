"""Énumérations du domaine (contrat commun)."""

from enum import Enum


class StatutCompte(Enum):
    """Statut d'un compte bancaire (RG7)."""

    ACTIF = "ACTIF"
    BLOQUE = "BLOQUE"


class TypeTransaction(Enum):
    """Type d'une transaction (section 4.3)."""

    DEPOT = "DEPOT"
    RETRAIT = "RETRAIT"
    VIREMENT_EMIS = "VIREMENT_EMIS"
    VIREMENT_RECU = "VIREMENT_RECU"
    ANNULATION = "ANNULATION"
    INTERETS = "INTERETS"  # intérêts annuels versés sur un compte d'épargne
