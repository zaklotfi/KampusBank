"""Espace administrateur (RG2, RG13, statistiques, intérêts annuels).

Toutes les méthodes publiques commencent par session.exiger_admin() (RG2).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from kampusbank.domaine import CompteBancaire, Transaction, TypeTransaction, User
from kampusbank.domaine.exceptions import (
    AucuneOperationAAnnulerError,
    CompteIntrouvableError,
    EmailDejaUtiliseError,
    InteretsDejaVersesError,
    UtilisateurIntrouvableError,
)
from kampusbank.persistance import Depot
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session
from kampusbank.service.validation import valider_email, valider_obligatoire, valider_telephone


@dataclass(frozen=True)
class Statistiques:
    """Chiffres affichés dans l'espace admin."""

    nb_clients: int
    nb_comptes: int
    # « Somme totale des dépôts » au sens bancaire : l'argent que les clients ont
    # confié à la banque, c'est-à-dire la somme des soldes de tous les comptes.
    total_depots: Decimal
    # Autre lecture possible : le total des opérations DEPOT effectuées,
    # moins les dépôts annulés (RG13). Affiché à côté pour lever l'ambiguïté.
    montant_depose: Decimal = Decimal("0.00")


class AdminService:
    """Supervision des clients et des comptes."""

    def __init__(
        self,
        depot: Depot,
        session: Session,
        horloge: Horloge = datetime.now,
        taux_interets: Mapping[str, Decimal] | None = None,
    ) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge
        # Taux annuels par code de type de compte, lus dans kampusbank.toml (EC7).
        self._taux_interets = dict(taux_interets or {})

    # --- Clients ------------------------------------------------------------
    def lister_clients(self) -> list[User]:
        """Tous les clients (sans les administrateurs), triés par nom puis prénom."""
        self._session.exiger_admin()
        clients = [u for u in self._depot.lister_users() if not u.admin]
        return sorted(clients, key=lambda u: (u.nom.lower(), u.prenom.lower(), u.id))

    def detail_client(self, user_id: int) -> tuple[User, list[CompteBancaire]]:
        """Le client et ses comptes. UtilisateurIntrouvableError s'il n'existe pas."""
        self._session.exiger_admin()
        client = self._client(user_id)
        return client, self._depot.lister_comptes_de(client.id)

    def modifier_client(
        self,
        user_id: int,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
    ) -> User:
        """Modifie un client, avec la même validation que le profil (EC5).

        Tout est validé avant la moindre modification.
        """
        self._session.exiger_admin()
        client = self._client(user_id)

        nouveau_nom = valider_obligatoire(nom, "nom") if nom is not None else client.nom
        nouveau_prenom = (
            valider_obligatoire(prenom, "prénom") if prenom is not None else client.prenom
        )
        nouvelle_adresse = (
            valider_obligatoire(adresse, "adresse") if adresse is not None else client.adresse
        )
        nouveau_telephone = (
            valider_telephone(telephone) if telephone is not None else client.telephone
        )
        nouvel_email = client.email
        if email is not None:
            nouvel_email = valider_email(email)
            existant = self._depot.trouver_user_par_email(nouvel_email)
            if existant is not None and existant.id != client.id:
                raise EmailDejaUtiliseError(f"L'email {nouvel_email} est déjà utilisé.")

        client.nom = nouveau_nom
        client.prenom = nouveau_prenom
        client.adresse = nouvelle_adresse
        client.telephone = nouveau_telephone
        client.email = nouvel_email
        self._depot.sauver_user(client)
        return client

    def supprimer_client(self, user_id: int) -> None:
        """Supprime le client et ses comptes. La confirmation est demandée par l'IHM.

        L'historique des transactions est conservé (traçabilité).
        """
        self._session.exiger_admin()
        client = self._client(user_id)
        for compte in self._depot.lister_comptes_de(client.id):
            self._depot.supprimer_compte(compte.id)
        self._depot.supprimer_user(client.id)

    def rechercher_clients(
        self,
        nom: str | None = None,
        email: str | None = None,
        numero_compte: str | None = None,
    ) -> list[User]:
        """Recherche combinable : tous les critères donnés doivent correspondre (ET).

        Recherche partielle et sans casse. nom cherche dans le nom et le prénom ;
        numero_compte cherche dans les IBAN, sans tenir compte des tirets ni espaces.
        Un critère vide ou None est ignoré.
        """
        clients = self.lister_clients()  # fait déjà exiger_admin
        if nom and nom.strip():
            cible = nom.strip().lower()
            clients = [
                c for c in clients
                if cible in c.nom.lower() or cible in c.prenom.lower()
                or cible in c.nom_complet.lower()
            ]
        if email and email.strip():
            cible = email.strip().lower()
            clients = [c for c in clients if cible in c.email.lower()]
        if numero_compte and _compacter(numero_compte):
            cible = _compacter(numero_compte)
            proprietaires = {
                c.proprietaire_id for c in self._depot.lister_comptes() if cible in _compacter(c.iban)
            }
            clients = [c for c in clients if c.id in proprietaires]
        return clients

    # --- Comptes ------------------------------------------------------------
    def lister_comptes(self) -> list[CompteBancaire]:
        """Tous les comptes bancaires."""
        self._session.exiger_admin()
        return self._depot.lister_comptes()

    def comptes_du_client(self, user_id: int) -> list[CompteBancaire]:
        """Comptes d'un client donné."""
        self._session.exiger_admin()
        return self._depot.lister_comptes_de(self._client(user_id).id)

    def bloquer_compte(self, compte_id: int) -> None:
        """Bloque un compte (RG7)."""
        self._session.exiger_admin()
        compte = self._compte(compte_id)
        compte.bloquer()
        self._depot.sauver_compte(compte)

    def debloquer_compte(self, compte_id: int) -> None:
        """Débloque un compte."""
        self._session.exiger_admin()
        compte = self._compte(compte_id)
        compte.debloquer()
        self._depot.sauver_compte(compte)

    def historique_compte(self, compte_id: int) -> list[Transaction]:
        """Historique complet d'un compte, du plus ancien au plus récent."""
        self._session.exiger_admin()
        return self._depot.lister_transactions_de(self._compte(compte_id).id)

    def annuler_derniere_operation(self, compte_id: int) -> Transaction:
        """RG13 : restaure les soldes et enregistre une transaction ANNULATION.

        On annule la dernière opération du compte (dépôt, retrait ou virement).
        Une annulation ne s'annule pas : si la dernière opération est déjà une
        ANNULATION, il n'y a plus rien à annuler. La transaction ANNULATION va
        dans le sens du remboursement : source = compte débité, destinataire =
        compte crédité. Les règles du domaine s'appliquent (compte bloqué,
        solde jamais négatif) : en cas d'erreur, rien n'est enregistré.

        Lève AucuneOperationAAnnulerError s'il n'y a rien à annuler.
        """
        self._session.exiger_admin()
        compte = self._compte(compte_id)
        historique = self._depot.lister_transactions_de(compte.id)
        if not historique or historique[-1].type is TypeTransaction.ANNULATION:
            raise AucuneOperationAAnnulerError(
                f"Le compte {compte.iban} n'a aucune opération à annuler."
            )
        derniere = historique[-1]

        # Pour annuler, l'argent repart dans l'autre sens.
        a_debiter = self._compte_optionnel(derniere.compte_destinataire_id)
        a_crediter = self._compte_optionnel(derniere.compte_source_id)
        if a_debiter is not None:
            a_debiter.debiter(derniere.montant)
        if a_crediter is not None:
            a_crediter.crediter(derniere.montant)

        annulation = Transaction(
            id=self._depot.prochain_id_transaction(),
            compte_source_id=a_debiter.id if a_debiter else None,
            compte_destinataire_id=a_crediter.id if a_crediter else None,
            type=TypeTransaction.ANNULATION,
            montant=derniere.montant,
            date=self._horloge(),
            libelle=f"Annulation de l'opération n°{derniere.id} ({derniere.type.value})",
        )
        modifies = [c for c in (a_debiter, a_crediter) if c is not None]
        self._depot.enregistrer_operation(modifies, [annulation])
        return annulation

    # --- Intérêts annuels ---------------------------------------------------
    def verser_interets(self) -> list[Transaction]:
        """Verse les intérêts de l'année sur chaque compte, en une seule opération.

        Chaque compte calcule lui-même ses intérêts (polymorphisme, EC2) avec le
        taux de son type lu dans la configuration. Les comptes bloqués ne
        reçoivent rien (RG7) et un montant nul ne crée pas de transaction.
        Lève InteretsDejaVersesError si les intérêts de l'année sont déjà versés.
        """
        self._session.exiger_admin()
        maintenant = self._horloge()
        deja_verses = any(
            t.type is TypeTransaction.INTERETS and t.date.year == maintenant.year
            for t in self._depot.lister_transactions()
        )
        if deja_verses:
            raise InteretsDejaVersesError(
                f"Les intérêts de {maintenant.year} ont déjà été versés."
            )

        prochain_id = self._depot.prochain_id_transaction()
        modifies: list[CompteBancaire] = []
        versements: list[Transaction] = []
        for compte in self._depot.lister_comptes():
            if compte.est_bloque:
                continue
            taux = self._taux_interets.get(compte.type, Decimal(0))
            montant = compte.calculer_interets(taux)
            if montant <= 0:
                continue
            compte.crediter(montant)
            modifies.append(compte)
            versements.append(
                Transaction(
                    id=prochain_id + len(versements),
                    compte_source_id=None,
                    compte_destinataire_id=compte.id,
                    type=TypeTransaction.INTERETS,
                    montant=montant,
                    date=maintenant,
                    libelle=f"Intérêts {maintenant.year} ({_pourcentage(taux)})",
                )
            )
        if versements:
            self._depot.enregistrer_operation(modifies, versements)
        return versements

    # --- Statistiques -------------------------------------------------------
    def statistiques(self) -> Statistiques:
        """Nombre de clients, de comptes, somme des soldes et total des dépôts effectués."""
        self._session.exiger_admin()
        comptes = self._depot.lister_comptes()
        transactions = self._depot.lister_transactions()
        deposes = sum(
            (t.montant for t in transactions if t.type is TypeTransaction.DEPOT), Decimal("0.00")
        )
        depots_annules = sum(
            (t.montant for t in _depots_annules(transactions)),
            Decimal("0.00"),
        )
        return Statistiques(
            nb_clients=sum(1 for u in self._depot.lister_users() if not u.admin),
            nb_comptes=len(comptes),
            total_depots=sum((c.solde for c in comptes), Decimal("0.00")),
            montant_depose=deposes - depots_annules,
        )

    # --- Interne --------------------------------------------------------------
    def _client(self, user_id: int) -> User:
        """Le client, ou UtilisateurIntrouvableError (un admin n'est pas un client)."""
        user = self._depot.trouver_user(user_id)
        if user is None or user.admin:
            raise UtilisateurIntrouvableError(f"Aucun client avec l'identifiant {user_id}.")
        return user

    def _compte(self, compte_id: int) -> CompteBancaire:
        compte = self._depot.trouver_compte(compte_id)
        if compte is None:
            raise CompteIntrouvableError(f"Aucun compte avec l'identifiant {compte_id}.")
        return compte

    def _compte_optionnel(self, compte_id: int | None) -> CompteBancaire | None:
        """Le compte s'il existe encore (il a pu être supprimé depuis l'opération)."""
        return self._depot.trouver_compte(compte_id) if compte_id is not None else None


def _depots_annules(transactions: list[Transaction]) -> list[Transaction]:
    """Les dépôts qui ont été annulés (RG13).

    Annuler un dépôt débite le compte sans rien créditer : l'annulation n'a
    qu'un compte source. Elle porte sur la dernière opération de ce compte,
    qu'on retrouve en remontant son historique (ce peut aussi être des intérêts).
    """
    ordre = sorted(transactions, key=lambda t: (t.date, t.id))
    annules: list[Transaction] = []
    for position, annulation in enumerate(ordre):
        if (
            annulation.type is not TypeTransaction.ANNULATION
            or annulation.compte_destinataire_id is not None
        ):
            continue
        compte = annulation.compte_source_id
        precedentes = [t for t in ordre[:position] if compte in t.comptes_concernes_ids]
        if precedentes and precedentes[-1].type is TypeTransaction.DEPOT:
            annules.append(precedentes[-1])
    return annules


def _pourcentage(taux: Decimal) -> str:
    """0.024 -> « 2,4 % »."""
    return format((taux * 100).normalize(), "f").replace(".", ",") + " %"


def _compacter(texte: str) -> str:
    """IBAN en majuscules, sans tirets ni espaces, pour comparer les saisies."""
    return "".join(c for c in texte.upper() if c.isalnum())
