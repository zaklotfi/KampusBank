"""Lance l'interface avec les services bidon, sans attendre les autres blocs.

Usage, depuis la racine du projet : python -m outils.demo_ihm

Comptes : alice@test.fr, bob@test.fr ou admin@test.fr, mot de passe Demo1234.
Rien n'est enregistré : les données disparaissent à la fermeture.
"""

from __future__ import annotations

from kampusbank.ihm.application import Application
from tests.faux_services import (
    FausseBanque,
    FauxAdminService,
    FauxAuthService,
    FauxCompteService,
    FauxOperationService,
    faux_valider_montant,
)


def creer_application() -> Application:
    """Application branchée sur une fausse banque."""
    banque = FausseBanque()
    return Application(
        FauxAuthService(banque),
        FauxCompteService(banque),
        FauxOperationService(banque),
        FauxAdminService(banque),
        convertir_montant=faux_valider_montant,
    )


if __name__ == "__main__":
    creer_application().lancer()
