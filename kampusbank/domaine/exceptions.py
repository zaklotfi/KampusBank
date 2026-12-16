"""Exceptions métier (EC4). Toutes dérivent de KampusBankError.

CONTRAT commun : on peut ajouter une exception, mais pas renommer ni
supprimer celles-ci sans prévenir le groupe.
"""


class KampusBankError(Exception):
    """Exception racine de l'application. L'IHM affiche son message."""


# --- Validation (RG14 à RG17) ---------------------------------------------
class ValidationError(KampusBankError):
    """Donnée saisie invalide."""


class EmailInvalideError(ValidationError):
    """RG14 : format d'email invalide."""


class EmailDejaUtiliseError(ValidationError):
    """RG14 : email déjà utilisé par un autre utilisateur."""


class TelephoneInvalideError(ValidationError):
    """RG15 : le téléphone doit contenir exactement 10 chiffres."""


class MotDePasseInvalideError(ValidationError):
    """RG16 : au moins 8 caractères, 1 majuscule et 1 chiffre."""


class MontantInvalideError(ValidationError):
    """RG17 : montant non positif ou avec plus de 2 décimales."""


class ChampObligatoireError(ValidationError):
    """Un champ obligatoire est vide."""


# --- Authentification et accès (RG1 à RG3) --------------------------------
class AuthentificationError(KampusBankError):
    """Problème d'authentification ou de droits."""


class IdentifiantsInvalidesError(AuthentificationError):
    """Email ou mot de passe incorrect."""


class UtilisateurBloqueError(AuthentificationError):
    """RG3 : trop d'échecs de connexion, compte utilisateur bloqué."""


class NonConnecteError(AuthentificationError):
    """RG2 : action réservée à un utilisateur connecté."""


class AccesRefuseError(AuthentificationError):
    """RG2 : action réservée à un administrateur, ou à un autre client."""


# --- Utilisateurs ----------------------------------------------------------
class UtilisateurIntrouvableError(KampusBankError):
    """Aucun utilisateur avec cet identifiant."""


# --- Comptes et opérations (RG4 à RG13) -----------------------------------
class CompteError(KampusBankError):
    """Erreur liée à un compte bancaire."""


class CompteIntrouvableError(CompteError):
    """Aucun compte avec cet identifiant ou cet IBAN."""


class TypeCompteInconnuError(CompteError):
    """Code de type de compte inconnu (EC2)."""


class CompteBloqueError(CompteError):
    """RG7 : un compte bloqué ne peut faire aucune transaction."""


class SoldeInsuffisantError(CompteError):
    """RG9 / RG10 / EC3 : le solde deviendrait négatif."""


class SoldeNonNulError(CompteError):
    """RG6 : suppression impossible, le solde n'est pas à 0,00 €."""


class PlafondDepasseError(CompteError):
    """RG8 à RG10 : montant hors des bornes (minimum 1 €, retrait max 1 000 €)."""


class VirementInvalideError(CompteError):
    """Virement impossible (par exemple vers le même compte)."""


class AucuneOperationAAnnulerError(CompteError):
    """RG13 : le compte n'a aucune opération annulable."""


class InteretsDejaVersesError(CompteError):
    """Les intérêts de l'année ont déjà été versés."""


# --- Technique -------------------------------------------------------------
class ConfigurationError(KampusBankError):
    """kampusbank.toml absent, illisible ou incomplet."""


class PersistanceError(KampusBankError):
    """Erreur de lecture ou d'écriture des données."""
