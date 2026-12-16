"""Dépôt MySQL (option du cahier des charges, EC6).

Même contrat que DepotJson : les services ne voient pas la différence.
Le schéma est dans persistance/sql/schema.sql. Nécessite : pip install -e ".[mysql]".
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from kampusbank.config import MySQLConfig
from kampusbank.domaine import (
    CompteBancaire,
    StatutCompte,
    Transaction,
    TypeTransaction,
    User,
    creer_compte,
)
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.persistance.depot import Depot

Ligne = dict[str, Any]

_SAUVER_USER = """
INSERT INTO utilisateur (id, nom, prenom, email, telephone, adresse, date_naissance,
                         mot_de_passe_hash, admin, echecs_connexion, bloque_jusqu_a)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE nom = VALUES(nom), prenom = VALUES(prenom), email = VALUES(email),
    telephone = VALUES(telephone), adresse = VALUES(adresse),
    date_naissance = VALUES(date_naissance), mot_de_passe_hash = VALUES(mot_de_passe_hash),
    admin = VALUES(admin), echecs_connexion = VALUES(echecs_connexion),
    bloque_jusqu_a = VALUES(bloque_jusqu_a)
"""

_SAUVER_COMPTE = """
INSERT INTO compte (id, type, proprietaire_id, iban, date_creation, solde, statut)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE solde = VALUES(solde), statut = VALUES(statut)
"""

_AJOUTER_TRANSACTION = """
INSERT INTO transaction_bancaire
    (id, compte_source_id, compte_destinataire_id, type, montant, date, libelle)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""


class DepotMySQL(Depot):
    """Implémentation de Depot dans une base MySQL (PyMySQL)."""

    def __init__(self, config: MySQLConfig) -> None:
        try:
            import pymysql
            import pymysql.cursors
        except ImportError as erreur:  # pragma: no cover - dépend de l'installation
            raise PersistanceError(
                "PyMySQL n'est pas installé : pip install -e \".[mysql]\""
            ) from erreur
        try:
            self._connexion = pymysql.connect(
                host=config.hote,
                port=config.port,
                user=config.utilisateur,
                password=config.mot_de_passe,
                database=config.base,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
        except pymysql.MySQLError as erreur:
            raise PersistanceError(f"Connexion MySQL impossible : {erreur}") from erreur
        self._erreur_mysql: type[Exception] = pymysql.MySQLError

    # --- Outils ---------------------------------------------------------------
    @contextmanager
    def _transaction(self) -> Iterator[Any]:
        """Tout ou rien : COMMIT si tout passe, ROLLBACK sinon (RG11)."""
        curseur = self._connexion.cursor()
        try:
            yield curseur
            self._connexion.commit()
        except self._erreur_mysql as erreur:
            self._connexion.rollback()
            raise PersistanceError(f"Erreur MySQL : {erreur}") from erreur
        except BaseException:
            self._connexion.rollback()
            raise
        finally:
            curseur.close()

    def _lignes(self, requete: str, *parametres: Any) -> list[Ligne]:
        with self._transaction() as curseur:
            curseur.execute(requete, parametres)
            return list(curseur.fetchall())

    def _suivant(self, table: str) -> int:
        ligne = self._lignes(f"SELECT COALESCE(MAX(id), 0) + 1 AS suivant FROM {table}")[0]
        return int(ligne["suivant"])

    def close(self) -> None:
        """Ferme la connexion."""
        self._connexion.close()

    # --- Conversions ----------------------------------------------------------
    @staticmethod
    def _vers_user(ligne: Ligne) -> User:
        naissance = ligne["date_naissance"]
        return User(
            id=int(ligne["id"]),
            nom=ligne["nom"],
            prenom=ligne["prenom"],
            email=ligne["email"],
            telephone=ligne["telephone"],
            adresse=ligne["adresse"],
            date_naissance=naissance if isinstance(naissance, date) else date.fromisoformat(
                str(naissance)
            ),
            mot_de_passe_hash=ligne["mot_de_passe_hash"],
            admin=bool(ligne["admin"]),
            echecs_connexion=int(ligne["echecs_connexion"]),
            bloque_jusqu_a=ligne["bloque_jusqu_a"],
        )

    @staticmethod
    def _vers_compte(ligne: Ligne) -> CompteBancaire:
        return creer_compte(
            ligne["type"],
            id=int(ligne["id"]),
            proprietaire_id=int(ligne["proprietaire_id"]),
            iban=ligne["iban"],
            date_creation=ligne["date_creation"],
            solde=Decimal(ligne["solde"]),
            statut=StatutCompte(ligne["statut"]),
        )

    @staticmethod
    def _vers_transaction(ligne: Ligne) -> Transaction:
        source = ligne["compte_source_id"]
        destinataire = ligne["compte_destinataire_id"]
        moment: datetime = ligne["date"]
        return Transaction(
            id=int(ligne["id"]),
            compte_source_id=int(source) if source is not None else None,
            compte_destinataire_id=int(destinataire) if destinataire is not None else None,
            type=TypeTransaction(ligne["type"]),
            montant=Decimal(ligne["montant"]),
            date=moment,
            libelle=ligne["libelle"],
        )

    @staticmethod
    def _params_compte(c: CompteBancaire) -> tuple[Any, ...]:
        return (c.id, c.type, c.proprietaire_id, c.iban, c.date_creation, c.solde, c.statut.value)

    @staticmethod
    def _params_transaction(t: Transaction) -> tuple[Any, ...]:
        return (
            t.id, t.compte_source_id, t.compte_destinataire_id, t.type.value, t.montant,
            t.date, t.libelle,
        )

    # --- Identifiants ---------------------------------------------------------
    def prochain_id_user(self) -> int:
        """Donne l'identifiant libre pour le prochain utilisateur."""
        return self._suivant("utilisateur")

    def prochain_id_compte(self) -> int:
        """Donne l'identifiant libre pour le prochain compte."""
        return self._suivant("compte")

    def prochain_id_transaction(self) -> int:
        """Donne l'identifiant libre pour la prochaine transaction."""
        return self._suivant("transaction_bancaire")

    # --- Utilisateurs ---------------------------------------------------------
    def sauver_user(self, user: User) -> None:
        """Insère l'utilisateur dans la table utilisateur, ou le met à jour s'il existe déjà."""
        with self._transaction() as curseur:
            curseur.execute(_SAUVER_USER, (
                user.id, user.nom, user.prenom, user.email, user.telephone, user.adresse,
                user.date_naissance, user.mot_de_passe_hash, user.admin,
                user.echecs_connexion, user.bloque_jusqu_a,
            ))

    def supprimer_user(self, user_id: int) -> None:
        """Supprime la ligne de l'utilisateur dans la table utilisateur."""
        with self._transaction() as curseur:
            curseur.execute("DELETE FROM utilisateur WHERE id = %s", (user_id,))

    def trouver_user(self, user_id: int) -> User | None:
        """Renvoie l'utilisateur qui a cet identifiant, ou None."""
        lignes = self._lignes("SELECT * FROM utilisateur WHERE id = %s", user_id)
        return self._vers_user(lignes[0]) if lignes else None

    def trouver_user_par_email(self, email: str) -> User | None:
        """Renvoie l'utilisateur qui a cet email (sans tenir compte de la casse), ou None."""
        lignes = self._lignes(
            "SELECT * FROM utilisateur WHERE LOWER(email) = %s", email.strip().lower()
        )
        return self._vers_user(lignes[0]) if lignes else None

    def lister_users(self) -> list[User]:
        """Renvoie tous les utilisateurs, clients et administrateurs."""
        return [self._vers_user(lg) for lg in self._lignes("SELECT * FROM utilisateur ORDER BY id")]

    # --- Comptes --------------------------------------------------------------
    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Insère le compte dans la table compte, ou le met à jour s'il existe déjà."""
        with self._transaction() as curseur:
            curseur.execute(_SAUVER_COMPTE, self._params_compte(compte))

    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime la ligne du compte dans la table compte."""
        with self._transaction() as curseur:
            curseur.execute("DELETE FROM compte WHERE id = %s", (compte_id,))

    def trouver_compte(self, compte_id: int) -> CompteBancaire | None:
        """Renvoie le compte qui a cet identifiant, ou None."""
        lignes = self._lignes("SELECT * FROM compte WHERE id = %s", compte_id)
        return self._vers_compte(lignes[0]) if lignes else None

    def trouver_compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Renvoie le compte qui a cet IBAN, ou None."""
        lignes = self._lignes("SELECT * FROM compte WHERE iban = %s", iban)
        return self._vers_compte(lignes[0]) if lignes else None

    def lister_comptes(self) -> list[CompteBancaire]:
        """Renvoie tous les comptes de la banque."""
        return [self._vers_compte(lg) for lg in self._lignes("SELECT * FROM compte ORDER BY id")]

    def lister_comptes_de(self, proprietaire_id: int) -> list[CompteBancaire]:
        """Renvoie les comptes qui appartiennent à ce client."""
        lignes = self._lignes(
            "SELECT * FROM compte WHERE proprietaire_id = %s ORDER BY id", proprietaire_id
        )
        return [self._vers_compte(lg) for lg in lignes]

    # --- Transactions ---------------------------------------------------------
    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Insère la transaction dans la table transaction_bancaire."""
        with self._transaction() as curseur:
            curseur.execute(_AJOUTER_TRANSACTION, self._params_transaction(transaction))

    def lister_transactions(self) -> list[Transaction]:
        """Renvoie toutes les transactions enregistrées."""
        lignes = self._lignes("SELECT * FROM transaction_bancaire ORDER BY id")
        return [self._vers_transaction(lg) for lg in lignes]

    def lister_transactions_de(self, compte_id: int) -> list[Transaction]:
        """Renvoie les transactions où ce compte est la source ou le destinataire."""
        lignes = self._lignes(
            "SELECT * FROM transaction_bancaire "
            "WHERE compte_source_id = %s OR compte_destinataire_id = %s ORDER BY id",
            compte_id, compte_id,
        )
        return [self._vers_transaction(lg) for lg in lignes]

    # --- Atomicité (RG11) -----------------------------------------------------
    def enregistrer_operation(
        self, comptes: list[CompteBancaire], transactions: list[Transaction]
    ) -> None:
        """Met à jour les comptes et insère les transactions dans une seule transaction SQL (RG11)."""
        with self._transaction() as curseur:
            for compte in comptes:
                curseur.execute(_SAUVER_COMPTE, self._params_compte(compte))
            for transaction in transactions:
                curseur.execute(_AJOUTER_TRANSACTION, self._params_transaction(transaction))

    def vider(self) -> None:
        """Efface toutes les données (réservé aux tests)."""
        with self._transaction() as curseur:
            for table in ("transaction_bancaire", "compte", "utilisateur"):
                curseur.execute(f"DELETE FROM {table}")
