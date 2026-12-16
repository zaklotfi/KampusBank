"""Classe abstraite Depot (EC6) : seul point d'accès des services aux données.

CONTRAT commun. Les services ne connaissent que cette classe ; JSON et MySQL
en sont deux implémentations interchangeables.

Conventions :
- les identifiants sont fournis par prochain_id_xxx() avant la création ;
- sauver_xxx fait un ajout OU une mise à jour (selon l'id) ;
- trouver_xxx renvoie None si rien n'est trouvé (c'est le service qui lève
  l'exception métier).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from kampusbank.domaine import CompteBancaire, Transaction, User


class Depot(ABC):
    """Interface de persistance."""

    # --- Identifiants -------------------------------------------------------
    @abstractmethod
    def prochain_id_user(self) -> int:
        """Renvoie un identifiant libre pour un nouvel utilisateur."""

    @abstractmethod
    def prochain_id_compte(self) -> int:
        """Renvoie un identifiant libre pour un nouveau compte."""

    @abstractmethod
    def prochain_id_transaction(self) -> int:
        """Renvoie un identifiant libre pour une nouvelle transaction."""

    # --- Utilisateurs -------------------------------------------------------
    @abstractmethod
    def sauver_user(self, user: User) -> None:
        """Ajoute ou met à jour un utilisateur."""

    @abstractmethod
    def supprimer_user(self, user_id: int) -> None:
        """Supprime un utilisateur (ses comptes sont supprimés par le service)."""

    @abstractmethod
    def trouver_user(self, user_id: int) -> User | None:
        """Renvoie l'utilisateur ou None."""

    @abstractmethod
    def trouver_user_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur ayant cet email (sans tenir compte de la casse) ou None."""

    @abstractmethod
    def lister_users(self) -> list[User]:
        """Renvoie tous les utilisateurs, administrateurs compris."""

    # --- Comptes ------------------------------------------------------------
    @abstractmethod
    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Ajoute ou met à jour un compte."""

    @abstractmethod
    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime un compte."""

    @abstractmethod
    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        """Renvoie le compte ou None."""

    @abstractmethod
    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte ayant cet IBAN ou None."""

    @abstractmethod
    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes."""

    @abstractmethod
    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes d'un client."""

    # --- Transactions -------------------------------------------------------
    @abstractmethod
    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute une transaction (elles ne sont jamais modifiées)."""

    @abstractmethod
    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions, de la plus ancienne à la plus récente."""

    @abstractmethod
    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        """Transactions où le compte est source ou destinataire, ordre chronologique.

        Attention : un virement donne deux transactions (EMIS et RECU) qui
        concernent toutes les deux les deux comptes.
        """

    # --- Atomicité (RG11) ---------------------------------------------------
    @abstractmethod
    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Enregistre en UNE fois des comptes modifiés et leurs transactions.

        Soit tout est enregistré, soit rien (RG11). Le service l'appelle pour
        chaque dépôt, retrait, virement et annulation.
        """
