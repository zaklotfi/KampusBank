"""Hachage des mots de passe avec bcrypt (RG1)."""

from __future__ import annotations

import bcrypt


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Renvoie le hash bcrypt (en str) du mot de passe, avec un sel aléatoire."""
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verifier_mot_de_passe(mot_de_passe: str, mot_de_passe_hash: str) -> bool:
    """Vrai si le mot de passe correspond au hash. Un hash mal formé donne False."""
    try:
        return bcrypt.checkpw(mot_de_passe.encode("utf-8"), mot_de_passe_hash.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return False
