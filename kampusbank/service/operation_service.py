"""Dépôt, retrait, virement, historique (RG7 à RG12, RG17). À implémenter : bloc D2.

Chaque opération réussie passe par depot.enregistrer_operation(...) (RG11, RG12).
Les bornes (1 €, 1 000 €) sont des constantes métier ici, pas des paramètres
de configuration (EC7 ne les cite pas).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kampusbank.domaine import Transaction, TypeTransaction
from kampusbank.persistance import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session

MONTANT_MINIMUM = Decimal("1.00")
RETRAIT_MAXIMUM = Decimal("1000.00")


class OperationService:
    """Opérations bancaires du client connecté."""

    def __init__(self, depot: Depot, session: Session, horloge: Horloge = datetime.now) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge

    def deposer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        """RG8 : 1,00 € minimum, compte actif."""
        raise NotImplementedError("Bloc D2 : deposer")

    def retirer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        """RG9 : entre 1,00 € et 1 000,00 €, le solde ne devient jamais négatif."""
        raise NotImplementedError("Bloc D2 : retirer")

    def virer(
        self, source_id: int, destination_id: int, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10, RG11 : virement entre deux comptes du client connecté.

        Renvoie (VIREMENT_EMIS, VIREMENT_RECU).
        """
        raise NotImplementedError("Bloc D2 : virer")

    def virer_par_iban(
        self, source_id: int, iban_destination: str, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10, RG11 : virement vers n'importe quel compte, désigné par son IBAN."""
        raise NotImplementedError("Bloc D2 : virer_par_iban")

    def historique(
        self,
        compte_id: int | None = None,
        type: TypeTransaction | None = None,
        debut: datetime | None = None,
        fin: datetime | None = None,
    ) -> list[Transaction]:
        """Transactions des comptes du client connecté, filtrées (None = pas de filtre)."""
        raise NotImplementedError("Bloc D2 : historique")
