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
    def comptes_concernes_ids(self) -> frozenset[int]:
        """Comptes dont l'historique affiche cette transaction.

        L'argent sort (RETRAIT, VIREMENT_EMIS) : le compte source.
        L'argent entre (DEPOT, VIREMENT_RECU) : le compte destinataire.
        ANNULATION : les deux comptes renseignés, car l'annulation d'un
        virement (RG13) rembourse l'un et débite l'autre en une seule transaction.
        """
        if self.type in (TypeTransaction.RETRAIT, TypeTransaction.VIREMENT_EMIS):
            ids = {self.compte_source_id}
        elif self.type in (TypeTransaction.DEPOT, TypeTransaction.VIREMENT_RECU):
            ids = {self.compte_destinataire_id}
        else:
            ids = {self.compte_source_id, self.compte_destinataire_id}
        return frozenset(i for i in ids if i is not None)
