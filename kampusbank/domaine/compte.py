"""Hiérarchie des comptes bancaires (section 4.2, EC2, EC3).

CONTRAT :
- chaque sous-classe déclare TYPE_CODE et LIBELLE, et définit libelle_type ;
- elle s'enregistre toute seule dans TYPES_COMPTE grâce à __init_subclass__ ;
- services et IHM utilisent creer_compte(type_code, ...) et TYPES_COMPTE,
  jamais de `if type == "PEL"`.

"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, ClassVar

from kampusbank.domaine.enums import StatutCompte
from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    MontantInvalideError,
    SoldeInsuffisantError,
    TypeCompteInconnuError,
)

TYPES_COMPTE: dict[str, type[CompteBancaire]] = {}
"""Registre des types de compte : code -> sous-classe."""


class CompteBancaire(ABC):
    """Compte bancaire abstrait. Le solde ne change que par crediter/debiter (EC3)."""

    TYPE_CODE: ClassVar[str]
    LIBELLE: ClassVar[str]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        TYPES_COMPTE[cls.TYPE_CODE] = cls

    def __init__(
        self,
        id: int,
        proprietaire_id: int,
        iban: str,
        date_creation: datetime,
        solde: Decimal = Decimal("0.00"),
        statut: StatutCompte = StatutCompte.ACTIF,
    ) -> None:
        self._id = id
        self._proprietaire_id = proprietaire_id
        self._iban = iban
        self._date_creation = date_creation
        self._solde = solde
        self._statut = statut

    # --- Lecture seule (EC3) ------------------------------------------------
    @property
    def id(self) -> int:
        """Identifiant unique."""
        return self._id

    @property
    def proprietaire_id(self) -> int:
        """Identifiant du client propriétaire."""
        return self._proprietaire_id

    @property
    def iban(self) -> str:
        """IBAN au format FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX (RG4)."""
        return self._iban

    @property
    def type(self) -> str:
        """Code du type : COURANT, LIVRET_A, PEL..."""
        return self.TYPE_CODE

    @property
    def solde(self) -> Decimal:
        """Solde courant."""
        return self._solde

    @property
    def statut(self) -> StatutCompte:
        """ACTIF ou BLOQUE."""
        return self._statut

    @property
    def date_creation(self) -> datetime:
        """Date d'ouverture."""
        return self._date_creation

    @property
    @abstractmethod
    def libelle_type(self) -> str:
        """Nom du type pour l'affichage (chaque sous-classe le définit)."""

    @property
    def est_bloque(self) -> bool:
        """Vrai si le compte est bloqué (RG7)."""
        return self._statut is StatutCompte.BLOQUE

    # --- Comportement (EC3 : seul moyen de modifier le solde) --------------
    def _verifier_mouvement(self, montant: Decimal) -> None:
        """Contrôles communs à crediter et debiter."""
        if self.est_bloque:
            raise CompteBloqueError(f"Le compte {self._iban} est bloqué.")
        if montant <= 0:
            raise MontantInvalideError("Le montant doit être strictement positif.")

    def crediter(self, montant: Decimal) -> None:
        """Ajoute montant au solde. Lève CompteBloqueError si bloqué (RG7)."""
        self._verifier_mouvement(montant)
        self._solde += montant

    def debiter(self, montant: Decimal) -> None:
        """Retire montant du solde.

        Lève CompteBloqueError (RG7) ou SoldeInsuffisantError si le solde
        deviendrait négatif (EC3).
        """
        self._verifier_mouvement(montant)
        if montant > self._solde:
            raise SoldeInsuffisantError(
                f"Solde insuffisant : {self._solde} € disponibles, {montant} € demandés."
            )
        self._solde -= montant

    def calculer_interets(self, taux_annuel: Decimal) -> Decimal:
        """Intérêts d'une année au taux donné (0.03 pour 3 %), arrondis au centime.

        Par défaut le solde est rémunéré ; une sous-classe peut redéfinir ce calcul
        (le compte courant ne rapporte rien). Le service n'a donc jamais à tester
        le type du compte (EC2).
        """
        if taux_annuel < 0:
            raise MontantInvalideError("Le taux d'intérêt ne peut pas être négatif.")
        return (self._solde * taux_annuel).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def bloquer(self) -> None:
        """Passe le compte au statut BLOQUE."""
        self._statut = StatutCompte.BLOQUE

    def debloquer(self) -> None:
        """Repasse le compte au statut ACTIF."""
        self._statut = StatutCompte.ACTIF

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self._id}, iban={self._iban!r}, solde={self._solde})"


class CompteCourant(CompteBancaire):
    """Compte courant."""

    TYPE_CODE = "COURANT"
    LIBELLE = "Compte courant"

    @property
    def libelle_type(self) -> str:
        """Nom affiché."""
        return self.LIBELLE

    def calculer_interets(self, taux_annuel: Decimal) -> Decimal:
        """Un compte courant n'est pas rémunéré, quel que soit le taux."""
        return Decimal("0.00")


class LivretA(CompteBancaire):
    """Livret A."""

    TYPE_CODE = "LIVRET_A"
    LIBELLE = "Livret A"

    @property
    def libelle_type(self) -> str:
        """Nom affiché."""
        return self.LIBELLE


class PEL(CompteBancaire):
    """Plan d'épargne logement."""

    TYPE_CODE = "PEL"
    LIBELLE = "PEL"

    @property
    def libelle_type(self) -> str:
        """Nom affiché."""
        return self.LIBELLE


def creer_compte(
    type_code: str,
    id: int,
    proprietaire_id: int,
    iban: str,
    date_creation: datetime,
    solde: Decimal = Decimal("0.00"),
    statut: StatutCompte = StatutCompte.ACTIF,
) -> CompteBancaire:
    """Fabrique un compte à partir de son code (utilisé par services et dépôts)."""
    try:
        classe = TYPES_COMPTE[type_code]
    except KeyError:
        raise TypeCompteInconnuError(f"Type de compte inconnu : {type_code}") from None
    return classe(id, proprietaire_id, iban, date_creation, solde, statut)


def generer_iban(
    iban_existe: Callable[[str], bool], aleatoire: random.Random | None = None
) -> str:
    """Génère un IBAN FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX unique (RG4).

    iban_existe : fonction qui dit si un IBAN est déjà pris (fournie par le service).
    aleatoire : générateur à fixer dans les tests pour avoir des IBAN prévisibles.
    """
    tirage = aleatoire or random.SystemRandom()
    while True:
        groupes = ["".join(tirage.choices("0123456789", k=4)) for _ in range(4)]
        fin = "".join(tirage.choices("0123456789", k=3))
        iban = "-".join(["FR76", "KPBK", *groupes, fin])
        if not iban_existe(iban):
            return iban
