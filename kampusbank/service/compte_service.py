"""Gestion des comptes du client connecté (RG4 à RG6)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kampusbank.domaine import TYPES_COMPTE, CompteBancaire, creer_compte, generer_iban
from kampusbank.domaine.exceptions import SoldeNonNulError
from kampusbank.persistance import Depot
from kampusbank.service.acces import compte_du_client
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session


class CompteService:
    """Comptes bancaires vus par un client."""

    def __init__(self, depot: Depot, session: Session, horloge: Horloge = datetime.now) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge

    def types_disponibles(self) -> dict[str, str]:
        """Codes et libellés des types de compte, pris dans TYPES_COMPTE (EC2)."""
        return {code: classe.LIBELLE for code, classe in TYPES_COMPTE.items()}

    def lister_mes_comptes(self) -> list[CompteBancaire]:
        """Comptes du client connecté."""
        client = self._session.exiger_connexion()
        return self._depot.lister_comptes_de(client.id)

    def detail_compte(self, compte_id: int) -> CompteBancaire:
        """Un compte du client connecté (AccesRefuseError si ce n'est pas le sien)."""
        client = self._session.exiger_connexion()
        return compte_du_client(self._depot, client, compte_id)

    def ouvrir_compte(self, type_code: str) -> CompteBancaire:
        """Ouvre un compte à 0,00 € avec un IBAN unique (RG4, RG5)."""
        client = self._session.exiger_connexion()
        iban = generer_iban(lambda candidat: self._depot.trouver_compte_par_iban(candidat) is not None)
        compte = creer_compte(
            type_code,
            id=self._depot.prochain_id_compte(),
            proprietaire_id=client.id,
            iban=iban,
            date_creation=self._horloge(),
        )
        self._depot.sauver_compte(compte)
        return compte

    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime le compte si son solde vaut exactement 0,00 € (RG6)."""
        client = self._session.exiger_connexion()
        compte = compte_du_client(self._depot, client, compte_id)
        if compte.solde != Decimal("0.00"):
            raise SoldeNonNulError(
                f"Impossible de supprimer le compte : il reste {compte.solde} € dessus."
            )
        self._depot.supprimer_compte(compte.id)
