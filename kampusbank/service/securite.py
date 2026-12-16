"""Hachage des mots de passe avec bcrypt (RG1). À implémenter : bloc B."""

from __future__ import annotations


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Renvoie le hash bcrypt (en str) du mot de passe."""
    raise NotImplementedError("Bloc B : hacher_mot_de_passe")


def verifier_mot_de_passe(mot_de_passe: str, mot_de_passe_hash: str) -> bool:
    """Vrai si le mot de passe correspond au hash."""
    raise NotImplementedError("Bloc B : verifier_mot_de_passe")
