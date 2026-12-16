"""Dépôt en mémoire, déjà fonctionnel.

Il sert à tester les services SANS attendre le DepotJson : c'est ce qui rend
les blocs indépendants. Les données disparaissent à la fin du programme.
"""

from __future__ import annotations

from kampusbank.domaine import CompteBancaire, Transaction, User
from kampusbank.persistance.depot import Depot


class DepotMemoire(Depot):
    """Implémentation de Depot avec de simples dictionnaires."""

    def __init__(self) -> None:
        self._users: dict[int, User] = {}
        self._comptes: dict[int, CompteBancaire] = {}
        self._transactions: list[Transaction] = []

    @staticmethod
    def _suivant(ids: list[int]) -> int:
        return max(ids, default=0) + 1

    def prochain_id_user(self) -> int:
        """Donne l'identifiant libre pour le prochain utilisateur."""
        return self._suivant(list(self._users))

    def prochain_id_compte(self) -> int:
        """Donne l'identifiant libre pour le prochain compte."""
        return self._suivant(list(self._comptes))

    def prochain_id_transaction(self) -> int:
        """Donne l'identifiant libre pour la prochaine transaction."""
        return self._suivant([t.id for t in self._transactions])

    def sauver_user(self, user: User) -> None:
        """Ajoute l'utilisateur en mémoire, ou le remplace s'il existe déjà."""
        self._users[user.id] = user

    def supprimer_user(self, user_id: int) -> None:
        """Retire l'utilisateur de la mémoire."""
        self._users.pop(user_id, None)

    def trouver_user(self, user_id: int) -> User | None:
        """Renvoie l'utilisateur qui a cet identifiant, ou None."""
        return self._users.get(user_id)

    def trouver_user_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur qui a cet email (sans tenir compte de la casse), ou None."""
        cible = email.strip().lower()
        return next((u for u in self._users.values() if u.email.lower() == cible), None)

    def lister_users(self) -> list[User]:
        """Renvoie tous les utilisateurs, clients et administrateurs."""
        return list(self._users.values())

    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Ajoute le compte en mémoire, ou le remplace s'il existe déjà."""
        self._comptes[compte.id] = compte

    def supprimer_compte(self, compte_id: int) -> None:
        """Retire le compte de la mémoire."""
        self._comptes.pop(compte_id, None)

    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        """Renvoie le compte qui a cet identifiant, ou None."""
        return self._comptes.get(compte_id)

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte qui a cet IBAN, ou None."""
        return next((c for c in self._comptes.values() if c.iban == iban), None)

    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes de la banque."""
        return list(self._comptes.values())

    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes qui appartiennent à ce client."""
        return [c for c in self._comptes.values() if c.proprietaire_id == proprietaire_id]

    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute la transaction à la fin de l'historique en mémoire."""
        self._transactions.append(transaction)

    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions enregistrées."""
        return list(self._transactions)

    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        """Renvoie les transactions où ce compte est la source ou le destinataire."""
        return [
            t
            for t in self._transactions
            if compte_id in (t.compte_source_id, t.compte_destinataire_id)
        ]

    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Enregistre les comptes modifiés et leurs transactions d'un seul coup (RG11)."""
        for compte in comptes:
            self.sauver_compte(compte)
        self._transactions.extend(transactions)
