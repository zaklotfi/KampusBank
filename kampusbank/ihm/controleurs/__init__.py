"""Contrôleurs du MVC (EC8). Aucun import de tkinter : ils se testent sans fenêtre."""

from kampusbank.ihm.controleurs.admin import ControleurAdmin, VueAdmin
from kampusbank.ihm.controleurs.client import ControleurClient, VueClient
from kampusbank.ihm.controleurs.connexion import ControleurConnexion, ControleurInscription

__all__ = [
    "ControleurAdmin",
    "ControleurClient",
    "ControleurConnexion",
    "ControleurInscription",
    "VueAdmin",
    "VueClient",
]
