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
        return self._suivant(list(self._users))

    def prochain_id_compte(self) -> int:
        return self._suivant(list(self._comptes))

    def prochain_id_transaction(self) -> int:
        return self._suivant([t.id for t in self._transactions])

    def sauver_user(self, user: User) -> None:
        self._users[user.id] = user

    def supprimer_user(self, user_id: int) -> None:
        self._users.pop(user_id, None)

    def trouver_user(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    def trouver_user_par_email(self, email: str) -> User | None:
        cible = email.strip().lower()
        return next((u for u in self._users.values() if u.email.lower() == cible), None)

    def lister_users(self) -> list[User]:
        return list(self._users.values())

    def sauver_compte(self, compte: CompteBancaire) -> None:
        self._comptes[compte.id] = compte

    def supprimer_compte(self, compte_id: int) -> None:
        self._comptes.pop(compte_id, None)

    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        return self._comptes.get(compte_id)

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        return next((c for c in self._comptes.values() if c.iban == iban), None)

    def lister_comptes(self) -> list[CompteBancaire]:
        return list(self._comptes.values())

    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        return [c for c in self._comptes.values() if c.proprietaire_id == proprietaire_id]

    def ajouter_transaction(self, transaction: Transaction) -> None:
        self._transactions.append(transaction)

    def lister_transactions(self) -> list[Transaction]:
        return list(self._transactions)

    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        return [
            t
            for t in self._transactions
            if compte_id in (t.compte_source_id, t.compte_destinataire_id)
        ]

    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        for compte in comptes:
            self.sauver_compte(compte)
        self._transactions.extend(transactions)
