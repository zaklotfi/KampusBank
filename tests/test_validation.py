"""Tests du bloc B : validation (RG14 à RG17) et bcrypt (RG1)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from kampusbank.domaine.exceptions import (
    ChampObligatoireError,
    EmailInvalideError,
    MontantInvalideError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
    ValidationError,
)
from kampusbank.service.securite import hacher_mot_de_passe, verifier_mot_de_passe
from kampusbank.service.validation import (
    valider_email,
    valider_montant,
    valider_mot_de_passe,
    valider_obligatoire,
    valider_telephone,
)


# --- RG14 : email -----------------------------------------------------------
def test_email_valide_est_nettoye() -> None:
    assert valider_email("  Jean.Dupont@Exemple.FR ") == "jean.dupont@exemple.fr"


@pytest.mark.parametrize(
    "email",
    ["", "jean", "jean@", "@exemple.fr", "jean@exemple", "jean dupont@exemple.fr",
     "jean@@exemple.fr", "jean..dupont@exemple.fr", "jean@exemple.f"],
)
def test_email_invalide(email: str) -> None:
    with pytest.raises(EmailInvalideError):
        valider_email(email)


# --- RG15 : téléphone -------------------------------------------------------
@pytest.mark.parametrize(
    ("saisie", "attendu"),
    [("0612345678", "0612345678"), ("06 12 34 56 78", "0612345678"), ("06.12.34.56.78", "0612345678")],
)
def test_telephone_valide(saisie: str, attendu: str) -> None:
    assert valider_telephone(saisie) == attendu


@pytest.mark.parametrize("telephone", ["", "061234567", "06123456789", "06123456ab", "+33612345678"])
def test_telephone_invalide(telephone: str) -> None:
    with pytest.raises(TelephoneInvalideError):
        valider_telephone(telephone)


# --- RG16 : mot de passe ----------------------------------------------------
def test_mot_de_passe_valide() -> None:
    assert valider_mot_de_passe("Secret12") == "Secret12"


@pytest.mark.parametrize(
    "mot_de_passe",
    ["Court1A", "sansmajuscule1", "SansChiffre", "12345678", ""],
    ids=["7-caracteres", "pas-de-majuscule", "pas-de-chiffre", "que-des-chiffres", "vide"],
)
def test_mot_de_passe_invalide(mot_de_passe: str) -> None:
    with pytest.raises(MotDePasseInvalideError):
        valider_mot_de_passe(mot_de_passe)


# --- RG17 : montants --------------------------------------------------------
@pytest.mark.parametrize(
    ("saisie", "attendu"),
    [
        ("12,50", Decimal("12.50")),
        ("12.50", Decimal("12.50")),
        (" 1 000,00 ", Decimal("1000.00")),
        ("0,01", Decimal("0.01")),
        ("7", Decimal("7.00")),
        (Decimal("3.1"), Decimal("3.10")),
        (Decimal("5.000"), Decimal("5.00")),
    ],
)
def test_montant_valide(saisie: Decimal | str, attendu: Decimal) -> None:
    resultat = valider_montant(saisie)
    assert resultat == attendu
    assert resultat.as_tuple().exponent == -2


@pytest.mark.parametrize(
    "saisie",
    ["", "abc", "0", "0,00", "-5", "12,345", "1,2,3", "NaN", "Infinity",
     Decimal(0), Decimal(-1), Decimal("0.001")],
)
def test_montant_invalide(saisie: Decimal | str) -> None:
    with pytest.raises(MontantInvalideError):
        valider_montant(saisie)


# --- Champ obligatoire ------------------------------------------------------
def test_champ_obligatoire_nettoye() -> None:
    assert valider_obligatoire("  Dupont ", "nom") == "Dupont"


@pytest.mark.parametrize("valeur", ["", "   ", "\t\n"])
def test_champ_obligatoire_vide(valeur: str) -> None:
    with pytest.raises(ChampObligatoireError, match="nom"):
        valider_obligatoire(valeur, "nom")


def test_toutes_les_erreurs_sont_des_validation_error() -> None:
    """EC4 : l'IHM peut toutes les attraper d'un coup."""
    for erreur in (EmailInvalideError, TelephoneInvalideError, MotDePasseInvalideError,
                   MontantInvalideError, ChampObligatoireError):
        assert issubclass(erreur, ValidationError)


# --- RG1 : bcrypt -----------------------------------------------------------
def test_hash_ne_contient_pas_le_mot_de_passe() -> None:
    mot_de_passe_hash = hacher_mot_de_passe("Secret12")
    assert "Secret12" not in mot_de_passe_hash
    assert mot_de_passe_hash.startswith("$2")


def test_verification_bon_et_mauvais_mot_de_passe() -> None:
    mot_de_passe_hash = hacher_mot_de_passe("Secret12")
    assert verifier_mot_de_passe("Secret12", mot_de_passe_hash)
    assert not verifier_mot_de_passe("secret12", mot_de_passe_hash)


def test_deux_hash_differents_pour_le_meme_mot_de_passe() -> None:
    """Le sel est aléatoire : deux utilisateurs au même mot de passe ont des hash différents."""
    assert hacher_mot_de_passe("Secret12") != hacher_mot_de_passe("Secret12")


def test_hash_mal_forme_renvoie_faux() -> None:
    assert not verifier_mot_de_passe("Secret12", "pas-un-hash")
