"""Dépôt, retrait, virement, historique (RG7 à RG12, RG17).

Chaque opération réussie passe par depot.enregistrer_operation(...) (RG11, RG12).
Les bornes (1 €, 1 000 €) sont des constantes métier ici, pas des paramètres
de configuration (EC7 ne les cite pas).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kampusbank.domaine import CompteBancaire, Transaction, TypeTransaction
from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    CompteIntrouvableError,
    PlafondDepasseError,
    VirementInvalideError,
)
from kampusbank.persistance import Depot
from kampusbank.service import validation
from kampusbank.service.acces import compte_du_client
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

    # --- Outils internes ----------------------------------------------------
    @staticmethod
    def _controler_montant(montant: Decimal, maximum: Decimal | None = None) -> Decimal:
        """RG17 puis bornes RG8 à RG10. Renvoie le montant validé."""
        montant = validation.valider_montant(montant)
        if montant < MONTANT_MINIMUM:
            raise PlafondDepasseError(f"Le montant minimum est de {MONTANT_MINIMUM} €.")
        if maximum is not None and montant > maximum:
            raise PlafondDepasseError(f"Le montant maximum est de {maximum} €.")
        return montant

    def _compte(self, compte_id: int) -> CompteBancaire:
        """Compte du client connecté (RG2)."""
        client = self._session.exiger_connexion()
        return compte_du_client(self._depot, client, compte_id)

    # --- Opérations ---------------------------------------------------------
    def deposer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        """RG8 : 1,00 € minimum, compte actif."""
        compte = self._compte(compte_id)
        montant = self._controler_montant(montant)
        compte.crediter(montant)
        transaction = Transaction(
            id=self._depot.prochain_id_transaction(),
            compte_source_id=None,
            compte_destinataire_id=compte.id,
            type=TypeTransaction.DEPOT,
            montant=montant,
            date=self._horloge(),
            libelle=libelle,
        )
        self._depot.enregistrer_operation([compte], [transaction])
        return transaction

    def retirer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        """RG9 : entre 1,00 € et 1 000,00 €, le solde ne devient jamais négatif."""
        compte = self._compte(compte_id)
        montant = self._controler_montant(montant, maximum=RETRAIT_MAXIMUM)
        compte.debiter(montant)
        transaction = Transaction(
            id=self._depot.prochain_id_transaction(),
            compte_source_id=compte.id,
            compte_destinataire_id=None,
            type=TypeTransaction.RETRAIT,
            montant=montant,
            date=self._horloge(),
            libelle=libelle,
        )
        self._depot.enregistrer_operation([compte], [transaction])
        return transaction

    def virer(
        self, source_id: int, destination_id: int, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10, RG11 : virement entre deux comptes du client connecté.

        Renvoie (VIREMENT_EMIS, VIREMENT_RECU).
        """
        source = self._compte(source_id)
        destination = self._compte(destination_id)
        return self._executer_virement(source, destination, montant, libelle)

    def virer_par_iban(
        self, source_id: int, iban_destination: str, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        """RG10, RG11 : virement vers n'importe quel compte, désigné par son IBAN."""
        source = self._compte(source_id)
        destination = self._depot.trouver_compte_par_iban(iban_destination.strip())
        if destination is None:
            raise CompteIntrouvableError(f"Aucun compte avec l'IBAN {iban_destination}.")
        return self._executer_virement(source, destination, montant, libelle)

    def _executer_virement(
        self,
        source: CompteBancaire,
        destination: CompteBancaire,
        montant: Decimal,
        libelle: str,
    ) -> tuple[Transaction, Transaction]:
        """Virement atomique (RG11) : tout est vérifié AVANT de toucher aux soldes."""
        if source.id == destination.id:
            raise VirementInvalideError("Le compte source et le compte destinataire sont identiques.")
        montant = self._controler_montant(montant)
        if destination.est_bloque:
            raise CompteBloqueError(f"Le compte destinataire {destination.iban} est bloqué.")
        # debiter peut encore échouer (source bloquée, solde insuffisant) : rien n'a
        # bougé à ce moment-là. Après, crediter ne peut plus échouer.
        source.debiter(montant)
        destination.crediter(montant)

        date = self._horloge()
        premier_id = self._depot.prochain_id_transaction()
        emis = Transaction(
            premier_id, source.id, destination.id, TypeTransaction.VIREMENT_EMIS, montant, date, libelle
        )
        recu = Transaction(
            premier_id + 1,
            source.id,
            destination.id,
            TypeTransaction.VIREMENT_RECU,
            montant,
            date,
            libelle,
        )
        self._depot.enregistrer_operation([source, destination], [emis, recu])
        return emis, recu

    # --- Historique ---------------------------------------------------------
    def historique(
        self,
        compte_id: int | None = None,
        type: TypeTransaction | None = None,
        debut: datetime | None = None,
        fin: datetime | None = None,
    ) -> list[Transaction]:
        """Transactions des comptes du client connecté, filtrées (None = pas de filtre).

        Chaque transaction apparaît sur les comptes qu'elle concerne
        (comptes_concernes_ids) : un virement entre ses comptes donne une ligne
        « émis » sur la source et une ligne « reçu » sur la destination ;
        l'annulation d'un virement apparaît sur les deux comptes.
        """
        client = self._session.exiger_connexion()
        if compte_id is not None:
            comptes = [compte_du_client(self._depot, client, compte_id)]
        else:
            comptes = self._depot.lister_comptes_de(client.id)

        ids = {compte.id for compte in comptes}
        resultat: dict[int, Transaction] = {}
        for compte in comptes:
            for transaction in self._depot.lister_transactions_de(compte.id):
                if not transaction.comptes_concernes_ids & ids:
                    continue
                if type is not None and transaction.type is not type:
                    continue
                if debut is not None and transaction.date < debut:
                    continue
                if fin is not None and transaction.date > fin:
                    continue
                resultat[transaction.id] = transaction
        return sorted(resultat.values(), key=lambda t: (t.date, t.id))
