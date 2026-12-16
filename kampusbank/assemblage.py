"""Module d'assemblage : injection des dépendances par constructeur (sans bibliothèque).

C'est le SEUL endroit qui choisit l'implémentation du dépôt selon la config.
À compléter ensemble à la fin (intégration).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kampusbank.config import Config, charger_config
from kampusbank.domaine.exceptions import ConfigurationError
from kampusbank.ihm.application import Application
from kampusbank.persistance import Depot, DepotJson
from kampusbank.service import AdminService, AuthService, CompteService, OperationService, Session


@dataclass
class Services:
    """Tous les services, prêts à être donnés aux contrôleurs."""

    auth: AuthService
    comptes: CompteService
    operations: OperationService
    admin: AdminService


def construire_depot(config: Config) -> Depot:
    """Choisit le dépôt d'après config.type_persistance (EC6, EC7)."""
    if config.type_persistance == "json":
        return DepotJson(config.fichier_donnees)
    if config.type_persistance == "mysql" and config.mysql is not None:
        # importé ici : PyMySQL n'est nécessaire que si on choisit MySQL
        from kampusbank.persistance.depot_mysql import DepotMySQL

        return DepotMySQL(config.mysql)
    raise ConfigurationError(f"Persistance non gérée : {config.type_persistance}")


def construire_services(config: Config, depot: Depot) -> Services:
    """Crée les services en leur injectant le dépôt, la session et la config."""
    session = Session()
    return Services(
        auth=AuthService(depot, session, config),
        comptes=CompteService(depot, session),
        operations=OperationService(depot, session),
        admin=AdminService(depot, session, taux_interets=config.taux_interets),
    )


def main() -> None:
    """Point d'entrée : lit la config, assemble et lance l'IHM."""
    config = charger_config(Path("kampusbank.toml"))
    services = construire_services(config, construire_depot(config))
    services.auth.creer_admin_initial()
    Application(services.auth, services.comptes, services.operations, services.admin).lancer()


if __name__ == "__main__":
    main()
