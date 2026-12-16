"""Gestion des comptes du client connecté (RG4 à RG6). À implémenter : bloc D2."""

from __future__ import annotations

from datetime import datetime

from kampusbank.domaine import CompteBancaire
from kampusbank.persistance import Depot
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
        raise NotImplementedError("Bloc D2 : types_disponibles")

    def lister_mes_comptes(self) -> list[CompteBancaire]:
        """Comptes du client connecté."""
        raise NotImplementedError("Bloc D2 : lister_mes_comptes")

    def detail_compte(self, compte_id: int) -> CompteBancaire:
        """Un compte du client connecté (AccesRefuseError si ce n'est pas le sien)."""
        raise NotImplementedError("Bloc D2 : detail_compte")

    def ouvrir_compte(self, type_code: str) -> CompteBancaire:
        """Ouvre un compte à 0,00 € avec un IBAN unique (RG4, RG5)."""
        raise NotImplementedError("Bloc D2 : ouvrir_compte")

    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime le compte si son solde vaut exactement 0,00 € (RG6)."""
        raise NotImplementedError("Bloc D2 : supprimer_compte")
