"""Validation centralisée (EC5) : RG14 à RG17, écrites UNE seule fois.

Utilisé par l'inscription, la modification de profil et les opérations.
Chaque fonction renvoie la valeur nettoyée ou lève une ValidationError.
L'unicité de l'email (RG14) se vérifie dans AuthService, car il faut le dépôt.

À implémenter : bloc B.
"""

from __future__ import annotations

from decimal import Decimal


def valider_email(email: str) -> str:
    """RG14 : renvoie l'email nettoyé (espaces retirés, minuscules) ou lève EmailInvalideError."""
    raise NotImplementedError("Bloc B : valider_email")


def valider_telephone(telephone: str) -> str:
    """RG15 : exactement 10 chiffres, sinon TelephoneInvalideError."""
    raise NotImplementedError("Bloc B : valider_telephone")


def valider_mot_de_passe(mot_de_passe: str) -> str:
    """RG16 : 8 caractères minimum, 1 majuscule, 1 chiffre, sinon MotDePasseInvalideError."""
    raise NotImplementedError("Bloc B : valider_mot_de_passe")


def valider_montant(montant: Decimal | str) -> Decimal:
    """RG17 : nombre positif, 2 décimales maximum, sinon MontantInvalideError.

    Accepte aussi une chaîne venant de l'IHM ("12,50" ou "12.50").
    """
    raise NotImplementedError("Bloc B : valider_montant")


def valider_obligatoire(valeur: str, nom_champ: str) -> str:
    """Renvoie valeur sans espaces autour, ou lève ChampObligatoireError si vide."""
    raise NotImplementedError("Bloc B : valider_obligatoire")
