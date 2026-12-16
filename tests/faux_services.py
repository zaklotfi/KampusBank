"""Services bidon pour l'IHM : mêmes méthodes que les vrais, données fixes en mémoire.

Ils permettent de tester les contrôleurs et d'essayer les fenêtres sans attendre
les blocs A à D. Ils ne remplacent PAS les vraies règles de gestion : seules
quelques erreurs sont simulées, pour vérifier qu'elles s'affichent bien.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from kampusbank.domaine import (
    TYPES_COMPTE,
    CompteBancaire,
    StatutCompte,
    Transaction,
    TypeTransaction,
    User,
    creer_compte,
)
from kampusbank.domaine.exceptions import (
    AucuneOperationAAnnulerError,
    CompteBloqueError,
    CompteIntrouvableError,
    EmailInvalideError,
    IdentifiantsInvalidesError,
    MontantInvalideError,
    PlafondDepasseError,
    SoldeInsuffisantError,
    SoldeNonNulError,
)
from kampusbank.service import Statistiques

DEBUT = datetime(2026, 12, 1, 9, 0)
MOT_DE_PASSE = "Demo1234"


def faux_valider_montant(texte: str) -> Decimal:
    """Version minimale de valider_montant (bloc B)."""
    try:
        return Decimal(texte.replace(",", "."))
    except InvalidOperation:
        raise MontantInvalideError(f"Montant invalide : « {texte} ».") from None


def _iban(numero: int) -> str:
    return f"FR76-KPBK-0000-0000-0000-{numero:04d}-000"


class FausseBanque:
    """Données partagées par les faux services : 1 admin, 2 clients, 3 comptes."""

    def __init__(self) -> None:
        self.connecte: User | None = None
        self.appels: list[str] = []
        self.users = {
            1: _user(1, "Admin", "Test", "admin@test.fr", admin=True),
            2: _user(2, "Dupont", "Alice", "alice@test.fr"),
            3: _user(3, "Martin", "Bob", "bob@test.fr"),
        }
        self.comptes: dict[int, CompteBancaire] = {
            1: creer_compte("COURANT", 1, 2, _iban(1), DEBUT),
            2: creer_compte("LIVRET_A", 2, 2, _iban(2), DEBUT),
            3: creer_compte("COURANT", 3, 3, _iban(3), DEBUT),
        }
        self.transactions: list[Transaction] = []
        self.ecrire(TypeTransaction.DEPOT, None, 1, "1500.00", "Salaire")
        self.ecrire(TypeTransaction.RETRAIT, 1, None, "200.00", "Courses")
        self.ecrire(TypeTransaction.VIREMENT_EMIS, 1, 2, "300.00", "Épargne")
        self.ecrire(TypeTransaction.VIREMENT_RECU, 1, 2, "300.00", "Épargne")
        self.ecrire(TypeTransaction.DEPOT, None, 3, "50.00", "")

    def ecrire(
        self,
        type: TypeTransaction,
        source: int | None,
        destination: int | None,
        montant: str | Decimal,
        libelle: str,
    ) -> Transaction:
        """Ajoute une transaction et met les soldes à jour."""
        numero = len(self.transactions) + 1
        valeur = Decimal(montant)
        date_operation = DEBUT + timedelta(days=numero)
        transaction = Transaction(
            numero, source, destination, type, valeur, date_operation, libelle
        )
        self.transactions.append(transaction)
        if source and type is not TypeTransaction.VIREMENT_RECU:
            self.remplacer(source, solde=self.comptes[source].solde - valeur)
        if destination and type is not TypeTransaction.VIREMENT_EMIS:
            self.remplacer(destination, solde=self.comptes[destination].solde + valeur)
        return transaction

    def remplacer(
        self, compte_id: int, solde: Decimal | None = None, statut: StatutCompte | None = None
    ) -> None:
        """Recrée le compte avec un nouveau solde ou statut (crediter/debiter = bloc A)."""
        c = self.compte(compte_id)
        self.comptes[compte_id] = creer_compte(
            c.type,
            c.id,
            c.proprietaire_id,
            c.iban,
            c.date_creation,
            c.solde if solde is None else solde,
            statut or c.statut,
        )

    def compte(self, compte_id: int) -> CompteBancaire:
        """Le compte, ou CompteIntrouvableError."""
        if compte_id not in self.comptes:
            raise CompteIntrouvableError("Compte introuvable.")
        return self.comptes[compte_id]

    def historique_de(self, compte_id: int) -> list[Transaction]:
        """Comme Depot.lister_transactions_de : un virement donne deux transactions."""
        return [
            t
            for t in self.transactions
            if compte_id in (t.compte_source_id, t.compte_destinataire_id)
        ]


def _user(id: int, nom: str, prenom: str, email: str, admin: bool = False) -> User:
    return User(
        id, nom, prenom, email, "0612345678", "2 rue des Tests", date(2000, 5, 17), "hash", admin
    )


class FauxAuthService:
    """Mêmes méthodes que AuthService. Mot de passe accepté : MOT_DE_PASSE."""

    def __init__(self, banque: FausseBanque) -> None:
        self._banque = banque

    def inscrire(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe: str,
    ) -> User:
        if "@" not in email:
            raise EmailInvalideError("Adresse email invalide.")
        id = max(self._banque.users) + 1
        user = User(id, nom, prenom, email, telephone, adresse, date_naissance, "hash")
        self._banque.users[id] = user
        return user

    def connecter(self, email: str, mot_de_passe: str) -> User:
        for user in self._banque.users.values():
            if user.email == email and mot_de_passe == MOT_DE_PASSE:
                self._banque.connecte = user
                return user
        raise IdentifiantsInvalidesError("Email ou mot de passe incorrect.")

    def deconnecter(self) -> None:
        self._banque.connecte = None

    def modifier_profil(
        self,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
        mot_de_passe: str | None = None,
    ) -> User:
        self._banque.appels.append(f"modifier_profil(mot_de_passe={mot_de_passe!r})")
        user = self._banque.connecte
        assert user is not None
        _modifier(user, nom, prenom, email, telephone, adresse)
        return user

    def creer_admin_initial(self) -> None:
        """Rien à faire : la fausse banque a déjà un admin."""


class FauxCompteService:
    """Mêmes méthodes que CompteService."""

    def __init__(self, banque: FausseBanque) -> None:
        self._banque = banque

    def types_disponibles(self) -> dict[str, str]:
        return {
            code: creer_compte(code, 0, 0, "", DEBUT).libelle_type for code in TYPES_COMPTE
        }

    def lister_mes_comptes(self) -> list[CompteBancaire]:
        user = self._banque.connecte
        assert user is not None
        return [c for c in self._banque.comptes.values() if c.proprietaire_id == user.id]

    def detail_compte(self, compte_id: int) -> CompteBancaire:
        return self._banque.compte(compte_id)

    def ouvrir_compte(self, type_code: str) -> CompteBancaire:
        user = self._banque.connecte
        assert user is not None
        id = max(self._banque.comptes) + 1
        compte = creer_compte(type_code, id, user.id, _iban(id), DEBUT)
        self._banque.comptes[id] = compte
        return compte

    def supprimer_compte(self, compte_id: int) -> None:
        if self._banque.compte(compte_id).solde:
            raise SoldeNonNulError("Le solde doit être à 0,00 € pour supprimer le compte.")
        del self._banque.comptes[compte_id]


class FauxOperationService:
    """Mêmes méthodes que OperationService."""

    def __init__(self, banque: FausseBanque) -> None:
        self._banque = banque

    def deposer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        self._verifier(compte_id)
        return self._banque.ecrire(TypeTransaction.DEPOT, None, compte_id, montant, libelle)

    def retirer(self, compte_id: int, montant: Decimal, libelle: str = "") -> Transaction:
        if montant > 1000:
            raise PlafondDepasseError("Un retrait est limité à 1 000,00 €.")
        self._verifier(compte_id, montant)
        return self._banque.ecrire(TypeTransaction.RETRAIT, compte_id, None, montant, libelle)

    def virer(
        self, source_id: int, destination_id: int, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        self._verifier(source_id, montant)
        self._verifier(destination_id)
        emis = self._banque.ecrire(
            TypeTransaction.VIREMENT_EMIS, source_id, destination_id, montant, libelle
        )
        recu = self._banque.ecrire(
            TypeTransaction.VIREMENT_RECU, source_id, destination_id, montant, libelle
        )
        return emis, recu

    def virer_par_iban(
        self, source_id: int, iban_destination: str, montant: Decimal, libelle: str = ""
    ) -> tuple[Transaction, Transaction]:
        for compte in self._banque.comptes.values():
            if compte.iban == iban_destination:
                return self.virer(source_id, compte.id, montant, libelle)
        raise CompteIntrouvableError("Aucun compte avec cet IBAN.")

    def historique(
        self,
        compte_id: int | None = None,
        type: TypeTransaction | None = None,
        debut: datetime | None = None,
        fin: datetime | None = None,
    ) -> list[Transaction]:
        return [
            t
            for t in self._banque.transactions
            if (compte_id is None or compte_id in (t.compte_source_id, t.compte_destinataire_id))
            and (type is None or t.type is type)
            and (debut is None or t.date >= debut)
            and (fin is None or t.date <= fin)
        ]

    def _verifier(self, compte_id: int, debit: Decimal = Decimal(0)) -> None:
        compte = self._banque.compte(compte_id)
        if compte.est_bloque:
            raise CompteBloqueError("Ce compte est bloqué.")
        if compte.solde < debit:
            raise SoldeInsuffisantError("Solde insuffisant.")


class FauxAdminService:
    """Mêmes méthodes que AdminService."""

    def __init__(self, banque: FausseBanque) -> None:
        self._banque = banque

    def lister_clients(self) -> list[User]:
        return [u for u in self._banque.users.values() if not u.admin]

    def detail_client(self, user_id: int) -> tuple[User, list[CompteBancaire]]:
        return self._banque.users[user_id], self.comptes_du_client(user_id)

    def modifier_client(
        self,
        user_id: int,
        nom: str | None = None,
        prenom: str | None = None,
        email: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
    ) -> User:
        user = self._banque.users[user_id]
        _modifier(user, nom, prenom, email, telephone, adresse)
        return user

    def supprimer_client(self, user_id: int) -> None:
        for compte in self.comptes_du_client(user_id):
            del self._banque.comptes[compte.id]
        del self._banque.users[user_id]

    def rechercher_clients(
        self,
        nom: str | None = None,
        email: str | None = None,
        numero_compte: str | None = None,
    ) -> list[User]:
        return [
            u
            for u in self.lister_clients()
            if (not nom or nom.lower() in u.nom_complet.lower())
            and (not email or email.lower() in u.email)
            and (
                not numero_compte
                or any(numero_compte in c.iban for c in self.comptes_du_client(u.id))
            )
        ]

    def lister_comptes(self) -> list[CompteBancaire]:
        return list(self._banque.comptes.values())

    def comptes_du_client(self, user_id: int) -> list[CompteBancaire]:
        return [c for c in self._banque.comptes.values() if c.proprietaire_id == user_id]

    def bloquer_compte(self, compte_id: int) -> None:
        self._banque.remplacer(compte_id, statut=StatutCompte.BLOQUE)

    def debloquer_compte(self, compte_id: int) -> None:
        self._banque.remplacer(compte_id, statut=StatutCompte.ACTIF)

    def historique_compte(self, compte_id: int) -> list[Transaction]:
        return self._banque.historique_de(compte_id)

    def annuler_derniere_operation(self, compte_id: int) -> Transaction:
        historique = self._banque.historique_de(compte_id)
        if not historique or historique[-1].type is TypeTransaction.ANNULATION:
            raise AucuneOperationAAnnulerError("Aucune opération à annuler.")
        derniere = historique[-1]
        return self._banque.ecrire(
            TypeTransaction.ANNULATION,
            derniere.compte_destinataire_id,
            derniere.compte_source_id,
            derniere.montant,
            "Annulation",
        )

    def statistiques(self) -> Statistiques:
        comptes = self.lister_comptes()
        total = sum((c.solde for c in comptes), Decimal("0.00"))
        deposes = sum(
            (t.montant for t in self._banque.transactions if t.type is TypeTransaction.DEPOT),
            Decimal("0.00"),
        )
        return Statistiques(len(self.lister_clients()), len(comptes), total, deposes)

    def verser_interets(self) -> list[Transaction]:
        return []


def _modifier(
    user: User,
    nom: str | None,
    prenom: str | None,
    email: str | None,
    telephone: str | None,
    adresse: str | None,
) -> None:
    user.nom = nom or user.nom
    user.prenom = prenom or user.prenom
    user.email = email or user.email
    user.telephone = telephone or user.telephone
    user.adresse = adresse or user.adresse
