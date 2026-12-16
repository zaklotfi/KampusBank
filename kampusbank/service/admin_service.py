"""Espace administrateur (RG2, RG13, statistiques). À implémenter : bloc D1.

Toutes les méthodes commencent par session.exiger_admin() (RG2).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from kampusbank.domaine import CompteBancaire, Transaction, User
from kampusbank.persistance import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session


@dataclass(frozen=True)
class Statistiques:
    """Chiffres affichés dans l'espace admin."""

    nb_clients: int
    nb_comptes: int
    total_depots: Decimal  # à trancher en groupe : somme des DEPOT ou somme des soldes


class AdminService:
    """Supervision des clients et des comptes."""

    def __init__(self, depot: Depot, session: Session, horloge: Horloge = datetime.now) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge

    # --- Clients ------------------------------------------------------------
    def lister_clients(self) -> list[User]:
        """Tous les clients (sans les administrateurs)."""
        raise NotImplementedError("Bloc D1 : lister_clients")

    def detail_client(self, user_id: int) -> tuple[User, list[CompteBancaire]]:
        """Le client et ses comptes. UtilisateurIntrouvableError s'il n'existe pas."""
        raise NotImplementedError("Bloc D1 : detail_client")

    def modifier_client(
        self,
        user_id: int,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
    ) -> User:
        """Modifie un client, avec la même validation que le profil (EC5)."""
        raise NotImplementedError("Bloc D1 : modifier_client")

    def supprimer_client(self, user_id: int) -> None:
        """Supprime le client et ses comptes. La confirmation est demandée par l'IHM."""
        raise NotImplementedError("Bloc D1 : supprimer_client")

    def rechercher_clients(
        self,
        nom: str | None = None,
        email: str | None = None,
        numero_compte: str | None = None,
    ) -> list[User]:
        """Recherche combinable : tous les critères donnés doivent correspondre (ET)."""
        raise NotImplementedError("Bloc D1 : rechercher_clients")

    # --- Comptes ------------------------------------------------------------
    def lister_comptes(self) -> list[CompteBancaire]:
        """Tous les comptes bancaires."""
        raise NotImplementedError("Bloc D1 : lister_comptes")

    def comptes_du_client(self, user_id: int) -> list[CompteBancaire]:
        """Comptes d'un client donné."""
        raise NotImplementedError("Bloc D1 : comptes_du_client")

    def bloquer_compte(self, compte_id: int) -> None:
        """Bloque un compte (RG7)."""
        raise NotImplementedError("Bloc D1 : bloquer_compte")

    def debloquer_compte(self, compte_id: int) -> None:
        """Débloque un compte."""
        raise NotImplementedError("Bloc D1 : debloquer_compte")

    def historique_compte(self, compte_id: int) -> list[Transaction]:
        """Historique complet d'un compte."""
        raise NotImplementedError("Bloc D1 : historique_compte")

    def annuler_derniere_operation(self, compte_id: int) -> Transaction:
        """RG13 : restaure les soldes et enregistre une transaction ANNULATION.

        Lève AucuneOperationAAnnulerError s'il n'y a rien à annuler.
        """
        raise NotImplementedError("Bloc D1 : annuler_derniere_operation")

    # --- Statistiques -------------------------------------------------------
    def statistiques(self) -> Statistiques:
        """Nombre de clients, de comptes et somme totale des dépôts."""
        raise NotImplementedError("Bloc D1 : statistiques")
