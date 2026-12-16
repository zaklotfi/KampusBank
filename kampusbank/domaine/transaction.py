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

    @property
    def compte_concerne_id(self) -> int | None:
        """Compte dont l'historique affiche cette transaction.

        L'argent sort (RETRAIT, VIREMENT_EMIS) : compte source.
        L'argent entre (DEPOT, VIREMENT_RECU) : compte destinataire.
        ANNULATION : le seul des deux qui est renseigné (une annulation
        par compte touché).
        """
        if self.type in (TypeTransaction.RETRAIT, TypeTransaction.VIREMENT_EMIS):
            return self.compte_source_id
        if self.type in (TypeTransaction.DEPOT, TypeTransaction.VIREMENT_RECU):
            return self.compte_destinataire_id
        return self.compte_destinataire_id or self.compte_source_id
