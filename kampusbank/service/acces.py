"""Contrôles d'accès communs aux services du client (RG2)."""

from __future__ import annotations

from kampusbank.domaine import CompteBancaire, User
from kampusbank.domaine.exceptions import AccesRefuseError, CompteIntrouvableError
from kampusbank.persistance import Depot


def trouver_compte(depot: Depot, compte_id: int) -> CompteBancaire:
    """Renvoie le compte, ou lève CompteIntrouvableError."""
    compte = depot.trouver_compte(compte_id)
    if compte is None:
        raise CompteIntrouvableError(f"Aucun compte avec l'identifiant {compte_id}.")
    return compte


def compte_du_client(depot: Depot, client: User, compte_id: int) -> CompteBancaire:
    """Renvoie le compte s'il appartient au client, sinon lève AccesRefuseError."""
    compte = trouver_compte(depot, compte_id)
    if compte.proprietaire_id != client.id:
        raise AccesRefuseError("Ce compte ne vous appartient pas.")
    return compte
