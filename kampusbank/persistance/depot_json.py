"""Dépôt JSON (EC6, obligatoire). À implémenter : bloc C.

Conseils :
- montants enregistrés en texte ("12.50") puis relus avec Decimal, jamais en float ;
- dates en ISO 8601 (isoformat / fromisoformat) ;
- comptes recréés avec creer_compte(type_code, ...) pour ne pas écrire de if sur le type ;
- écriture dans un fichier temporaire puis os.replace pour ne jamais laisser
  un fichier à moitié écrit (utile pour enregistrer_operation, RG11).
"""

from __future__ import annotations

from pathlib import Path

from kampusbank.domaine import CompteBancaire, Transaction, User
from kampusbank.persistance.depot import Depot

_A_FAIRE = "Bloc C : DepotJson"


class DepotJson(Depot):
    """Implémentation de Depot dans un fichier JSON."""

    def __init__(self, fichier: Path) -> None:
        self._fichier = fichier

    def prochain_id_user(self) -> int:
        raise NotImplementedError(_A_FAIRE)

    def prochain_id_compte(self) -> int:
        raise NotImplementedError(_A_FAIRE)

    def prochain_id_transaction(self) -> int:
        raise NotImplementedError(_A_FAIRE)

    def sauver_user(self, user: User) -> None:
        raise NotImplementedError(_A_FAIRE)

    def supprimer_user(self, user_id: int) -> None:
        raise NotImplementedError(_A_FAIRE)

    def trouver_user(self, user_id: int) -> User | None:
        raise NotImplementedError(_A_FAIRE)

    def trouver_user_par_email(self, email: str) -> User | None:
        raise NotImplementedError(_A_FAIRE)

    def lister_users(self) -> list[User]:
        raise NotImplementedError(_A_FAIRE)

    def sauver_compte(self, compte: CompteBancaire) -> None:
        raise NotImplementedError(_A_FAIRE)

    def supprimer_compte(self, compte_id: int) -> None:
        raise NotImplementedError(_A_FAIRE)

    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        raise NotImplementedError(_A_FAIRE)

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        raise NotImplementedError(_A_FAIRE)

    def lister_comptes(self) -> list[CompteBancaire]:
        raise NotImplementedError(_A_FAIRE)

    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        raise NotImplementedError(_A_FAIRE)

    def ajouter_transaction(self, transaction: Transaction) -> None:
        raise NotImplementedError(_A_FAIRE)

    def lister_transactions(self) -> list[Transaction]:
        raise NotImplementedError(_A_FAIRE)

    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        raise NotImplementedError(_A_FAIRE)

    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        raise NotImplementedError(_A_FAIRE)
