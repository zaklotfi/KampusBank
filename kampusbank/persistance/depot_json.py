"""Dépôt JSON (EC6, obligatoire).

- montants enregistrés en texte ("12.50") puis relus avec Decimal, jamais en float ;
- dates en ISO 8601 ;
- comptes recréés avec creer_compte(type_code, ...), sans if sur le type ;
- chaque écriture passe par un fichier temporaire puis os.replace : le fichier n'est
  jamais à moitié écrit, et enregistrer_operation est tout ou rien (RG11).

Les données sont gardées en mémoire sous forme de dictionnaires. Chaque modification
prépare une copie, l'écrit sur le disque, et ne remplace la version en mémoire
qu'une fois l'écriture réussie.
"""

from __future__ import annotations

import copy
import json
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from kampusbank.domaine import CompteBancaire, Transaction, User
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.persistance.depot import Depot
from kampusbank.persistance.serialisation import (
    compte_vers_dict,
    dict_vers_compte,
    dict_vers_transaction,
    dict_vers_user,
    transaction_vers_dict,
    user_vers_dict,
)

Donnees = dict[str, Any]
VERSION_FORMAT = 1


def _vide() -> Donnees:
    return {"version": VERSION_FORMAT, "users": [], "comptes": [], "transactions": []}


class DepotJson(Depot):
    """Implémentation de Depot dans un fichier JSON."""

    def __init__(self, fichier: Path) -> None:
        self._fichier = Path(fichier)
        self._donnees = self._lire()

    # --- Lecture / écriture du fichier ---------------------------------------
    def _lire(self) -> Donnees:
        if not self._fichier.exists():
            return _vide()
        try:
            with self._fichier.open(encoding="utf-8") as f:
                donnees = json.load(f)
        except (OSError, json.JSONDecodeError) as erreur:
            raise PersistanceError(f"Fichier de données illisible : {self._fichier}") from erreur
        if not isinstance(donnees, dict) or not all(
            isinstance(donnees.get(cle), list) for cle in ("users", "comptes", "transactions")
        ):
            raise PersistanceError(f"Fichier de données mal formé : {self._fichier}")
        return donnees

    def _ecrire(self, donnees: Donnees) -> None:
        """Écrit dans un fichier temporaire du même dossier puis le renomme (atomique)."""
        dossier = self._fichier.parent
        try:
            dossier.mkdir(parents=True, exist_ok=True)
            descripteur, temporaire = tempfile.mkstemp(
                dir=dossier, prefix=f".{self._fichier.name}.", suffix=".tmp"
            )
            try:
                with os.fdopen(descripteur, "w", encoding="utf-8") as f:
                    json.dump(donnees, f, ensure_ascii=False, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temporaire, self._fichier)
            except BaseException:
                Path(temporaire).unlink(missing_ok=True)
                raise
        except OSError as erreur:
            raise PersistanceError(f"Écriture impossible : {self._fichier}") from erreur

    def _modifier(self, changement: Callable[[Donnees], None]) -> None:
        """Applique changement sur une copie ; la mémoire ne change que si l'écriture réussit."""
        nouvelles = copy.deepcopy(self._donnees)
        changement(nouvelles)
        self._ecrire(nouvelles)
        self._donnees = nouvelles

    @staticmethod
    def _remplacer(liste: list[Donnees], element: Donnees) -> None:
        """Ajoute element, ou remplace celui qui a le même id."""
        for i, existant in enumerate(liste):
            if existant["id"] == element["id"]:
                liste[i] = element
                return
        liste.append(element)

    @staticmethod
    def _suivant(liste: list[Donnees]) -> int:
        return max((int(e["id"]) for e in liste), default=0) + 1

    # --- Identifiants ---------------------------------------------------------
    def prochain_id_user(self) -> int:
        """Donne l'identifiant libre pour le prochain utilisateur."""
        return self._suivant(self._donnees["users"])

    def prochain_id_compte(self) -> int:
        """Donne l'identifiant libre pour le prochain compte."""
        return self._suivant(self._donnees["comptes"])

    def prochain_id_transaction(self) -> int:
        """Donne l'identifiant libre pour la prochaine transaction."""
        return self._suivant(self._donnees["transactions"])

    # --- Utilisateurs ---------------------------------------------------------
    def sauver_user(self, user: User) -> None:
        """Ajoute l'utilisateur, ou le remplace s'il existe déjà, puis réécrit le fichier JSON."""
        self._modifier(lambda d: self._remplacer(d["users"], user_vers_dict(user)))

    def supprimer_user(self, user_id: int) -> None:
        """Retire l'utilisateur du fichier JSON."""
        def changement(d: Donnees) -> None:
            """Modification appliquée aux données avant l'écriture du fichier."""
            d["users"] = [u for u in d["users"] if u["id"] != user_id]

        self._modifier(changement)

    def trouver_user(self, user_id: int) -> User | None:
        """Renvoie l'utilisateur qui a cet identifiant, ou None."""
        return next((u for u in self.lister_users() if u.id == user_id), None)

    def trouver_user_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur qui a cet email (sans tenir compte de la casse), ou None."""
        cible = email.strip().lower()
        return next((u for u in self.lister_users() if u.email.lower() == cible), None)

    def lister_users(self) -> list[User]:
        """Renvoie tous les utilisateurs, clients et administrateurs."""
        return [dict_vers_user(u) for u in self._donnees["users"]]

    # --- Comptes --------------------------------------------------------------
    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Ajoute le compte, ou le remplace s'il existe déjà, puis réécrit le fichier JSON."""
        self._modifier(lambda d: self._remplacer(d["comptes"], compte_vers_dict(compte)))

    def supprimer_compte(self, compte_id: int) -> None:
        """Retire le compte du fichier JSON."""
        def changement(d: Donnees) -> None:
            """Modification appliquée aux données avant l'écriture du fichier."""
            d["comptes"] = [c for c in d["comptes"] if c["id"] != compte_id]

        self._modifier(changement)

    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        """Renvoie le compte qui a cet identifiant, ou None."""
        return next((c for c in self.lister_comptes() if c.id == compte_id), None)

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte qui a cet IBAN, ou None."""
        return next((c for c in self.lister_comptes() if c.iban == iban), None)

    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes de la banque."""
        return [dict_vers_compte(c) for c in self._donnees["comptes"]]

    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes qui appartiennent à ce client."""
        return [c for c in self.lister_comptes() if c.proprietaire_id == proprietaire_id]

    # --- Transactions ---------------------------------------------------------
    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute la transaction à la fin de l'historique et réécrit le fichier JSON."""
        self._modifier(lambda d: d["transactions"].append(transaction_vers_dict(transaction)))

    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions enregistrées."""
        return [dict_vers_transaction(t) for t in self._donnees["transactions"]]

    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        """Renvoie les transactions où ce compte est la source ou le destinataire."""
        return [
            t
            for t in self.lister_transactions()
            if compte_id in (t.compte_source_id, t.compte_destinataire_id)
        ]

    # --- Atomicité (RG11) -----------------------------------------------------
    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Écrit les comptes modifiés et leurs transactions en une seule écriture du fichier (RG11)."""
        def changement(d: Donnees) -> None:
            """Modification appliquée aux données avant l'écriture du fichier."""
            for compte in comptes:
                self._remplacer(d["comptes"], compte_vers_dict(compte))
            d["transactions"].extend(transaction_vers_dict(t) for t in transactions)

        self._modifier(changement)
