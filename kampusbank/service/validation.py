"""Validation centralisée (EC5) : RG14 à RG17, écrites UNE seule fois.

Utilisé par l'inscription, la modification de profil et les opérations.
Chaque fonction renvoie la valeur nettoyée ou lève une ValidationError.
L'unicité de l'email (RG14) se vérifie dans AuthService, car il faut le dépôt.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from kampusbank.domaine.exceptions import (
    ChampObligatoireError,
    EmailInvalideError,
    MontantInvalideError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
)

# partie-locale@domaine.extension, sans espace et avec un seul « @ »
_MOTIF_EMAIL = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$")
_MOTIF_TELEPHONE = re.compile(r"^[0-9]{10}$")
_LONGUEUR_MIN_MOT_DE_PASSE = 8
_CENTIME = Decimal("0.01")


def valider_email(email: str) -> str:
    """RG14 : renvoie l'email nettoyé (espaces retirés, minuscules) ou lève EmailInvalideError."""
    nettoye = email.strip().lower()
    if not _MOTIF_EMAIL.fullmatch(nettoye) or ".." in nettoye:
        raise EmailInvalideError(f"Adresse email invalide : « {email.strip()} ».")
    return nettoye


def valider_telephone(telephone: str) -> str:
    """RG15 : exactement 10 chiffres, sinon TelephoneInvalideError.

    Les espaces, points et tirets de présentation (« 06 12 34 56 78 ») sont retirés.
    """
    nettoye = re.sub(r"[\s.\-]", "", telephone)
    if not _MOTIF_TELEPHONE.fullmatch(nettoye):
        raise TelephoneInvalideError("Le téléphone doit contenir exactement 10 chiffres.")
    return nettoye


def valider_mot_de_passe(mot_de_passe: str) -> str:
    """RG16 : 8 caractères minimum, 1 majuscule, 1 chiffre, sinon MotDePasseInvalideError."""
    if (
        len(mot_de_passe) < _LONGUEUR_MIN_MOT_DE_PASSE
        or not any(c.isupper() for c in mot_de_passe)
        or not any(c.isdigit() for c in mot_de_passe)
    ):
        raise MotDePasseInvalideError(
            "Le mot de passe doit contenir au moins 8 caractères, "
            "dont 1 majuscule et 1 chiffre."
        )
    return mot_de_passe


def valider_montant(montant: Decimal | str) -> Decimal:
    """RG17 : nombre positif, 2 décimales maximum, sinon MontantInvalideError.

    Accepte aussi une chaîne venant de l'IHM ("12,50" ou "12.50").
    """
    if isinstance(montant, str):
        texte = montant.strip().replace(" ", "").replace(",", ".")
        try:
            valeur = Decimal(texte)
        except InvalidOperation:
            raise MontantInvalideError(f"Montant invalide : « {montant.strip()} ».") from None
    elif isinstance(montant, Decimal):
        valeur = montant
    else:
        raise MontantInvalideError("Le montant doit être un Decimal ou une chaîne.")

    if not valeur.is_finite() or valeur <= 0:
        raise MontantInvalideError("Le montant doit être un nombre strictement positif.")
    if valeur != valeur.quantize(_CENTIME):
        raise MontantInvalideError("Le montant ne peut pas avoir plus de 2 décimales.")
    return valeur.quantize(_CENTIME)


def valider_obligatoire(valeur: str, nom_champ: str) -> str:
    """Renvoie valeur sans espaces autour, ou lève ChampObligatoireError si vide."""
    nettoye = valeur.strip()
    if not nettoye:
        raise ChampObligatoireError(f"Le champ « {nom_champ} » est obligatoire.")
    return nettoye
