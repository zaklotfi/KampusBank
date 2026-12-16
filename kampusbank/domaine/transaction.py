"""Classe Transaction, immuable (section 4.3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from kampusbank.domaine.enums import TypeTransaction


@dataclass(frozen=True)
class Transaction:
    """Opération inscrite dans l'historique (RG12). Ne se modifie jamais.

    - DEPOT : compte_source_id vaut None.
    - RETRAIT : compte_destinataire_id vaut None.
    - Un virement produit deux transactions (RG11) : VIREMENT_EMIS et VIREMENT_RECU.
    - ANNULATION : trace de l'annulation d'une opération (RG13).
    """

    id: int
    compte_source_id: int | None
    compte_destinataire_id: int | None
    type: TypeTransaction
    montant: Decimal
    date: datetime
    libelle: str = ""
