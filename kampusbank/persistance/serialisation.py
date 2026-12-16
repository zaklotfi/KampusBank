"""Conversion objets du domaine <-> dictionnaires JSON (partagée par les dépôts).

Montants en texte ("12.50") relus avec Decimal (jamais de float), dates en ISO 8601,
comptes recréés avec creer_compte pour ne jamais tester le type à la main (EC2).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from kampusbank.domaine import (
    CompteBancaire,
    StatutCompte,
    Transaction,
    TypeTransaction,
    User,
    creer_compte,
)

Dict = dict[str, Any]


def user_vers_dict(user: User) -> Dict:
    """Transforme un utilisateur en dictionnaire prêt à écrire en JSON."""
    return {
        "id": user.id,
        "nom": user.nom,
        "prenom": user.prenom,
        "email": user.email,
        "telephone": user.telephone,
        "adresse": user.adresse,
        "date_naissance": user.date_naissance.isoformat(),
        "mot_de_passe_hash": user.mot_de_passe_hash,
        "admin": user.admin,
        "echecs_connexion": user.echecs_connexion,
        "bloque_jusqu_a": user.bloque_jusqu_a.isoformat() if user.bloque_jusqu_a else None,
    }


def dict_vers_user(d: Dict) -> User:
    """Recrée un utilisateur (Client ou Admin) à partir de son dictionnaire JSON."""
    bloque = d.get("bloque_jusqu_a")
    return User(
        id=int(d["id"]),
        nom=d["nom"],
        prenom=d["prenom"],
        email=d["email"],
        telephone=d["telephone"],
        adresse=d["adresse"],
        date_naissance=date.fromisoformat(d["date_naissance"]),
        mot_de_passe_hash=d["mot_de_passe_hash"],
        admin=bool(d.get("admin", False)),
        echecs_connexion=int(d.get("echecs_connexion", 0)),
        bloque_jusqu_a=datetime.fromisoformat(bloque) if bloque else None,
    )


def compte_vers_dict(compte: CompteBancaire) -> Dict:
    """Transforme un compte en dictionnaire prêt à écrire en JSON."""
    return {
        "id": compte.id,
        "type": compte.type,
        "proprietaire_id": compte.proprietaire_id,
        "iban": compte.iban,
        "date_creation": compte.date_creation.isoformat(),
        "solde": str(compte.solde),
        "statut": compte.statut.value,
    }


def dict_vers_compte(d: Dict) -> CompteBancaire:
    """Recrée le bon type de compte à partir de son dictionnaire JSON."""
    return creer_compte(
        d["type"],
        id=int(d["id"]),
        proprietaire_id=int(d["proprietaire_id"]),
        iban=d["iban"],
        date_creation=datetime.fromisoformat(d["date_creation"]),
        solde=Decimal(d["solde"]),
        statut=StatutCompte(d["statut"]),
    )


def transaction_vers_dict(t: Transaction) -> Dict:
    """Transforme une transaction en dictionnaire prêt à écrire en JSON."""
    return {
        "id": t.id,
        "compte_source_id": t.compte_source_id,
        "compte_destinataire_id": t.compte_destinataire_id,
        "type": t.type.value,
        "montant": str(t.montant),
        "date": t.date.isoformat(),
        "libelle": t.libelle,
    }


def dict_vers_transaction(d: Dict) -> Transaction:
    """Recrée une transaction à partir de son dictionnaire JSON."""
    source = d.get("compte_source_id")
    destinataire = d.get("compte_destinataire_id")
    return Transaction(
        id=int(d["id"]),
        compte_source_id=int(source) if source is not None else None,
        compte_destinataire_id=int(destinataire) if destinataire is not None else None,
        type=TypeTransaction(d["type"]),
        montant=Decimal(d["montant"]),
        date=datetime.fromisoformat(d["date"]),
        libelle=d.get("libelle", ""),
    )
