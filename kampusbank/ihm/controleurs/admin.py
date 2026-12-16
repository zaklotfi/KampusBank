"""Contrôleur de l'espace administrateur (O4)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from decimal import Decimal
from typing import Protocol

from kampusbank.domaine import CompteBancaire, User
from kampusbank.ihm.controleurs.base import Controleur, Vue
from kampusbank.ihm.presentation import LigneHistorique, formater_montant, lignes_historique
from kampusbank.service import AdminService, AuthService, Statistiques


class VueAdmin(Vue, Protocol):
    """Ce que le contrôleur demande à la vue de l'espace administrateur."""

    def afficher_clients(self, clients: Sequence[User]) -> None:
        """Affiche la liste des clients."""

    def afficher_client(self, client: User, comptes: Sequence[CompteBancaire]) -> None:
        """Affiche la fiche d'un client et ses comptes."""

    def effacer_client(self) -> None:
        """Vide la fiche client."""

    def afficher_comptes(
        self, comptes: Sequence[CompteBancaire], proprietaires: dict[int, str]
    ) -> None:
        """Affiche tous les comptes, avec le nom de leur propriétaire."""

    def afficher_historique(self, lignes: Sequence[LigneHistorique]) -> None:
        """Affiche l'historique du compte choisi."""

    def afficher_statistiques(self, statistiques: Statistiques) -> None:
        """Affiche les chiffres globaux."""


class ControleurAdmin(Controleur[VueAdmin]):
    """Supervision des clients et des comptes."""

    def __init__(
        self, auth: AuthService, admin: AdminService, a_la_deconnexion: Callable[[], None]
    ) -> None:
        self._auth = auth
        self._admin = admin
        self._a_la_deconnexion = a_la_deconnexion
        # Derniers critères de recherche : (nom, email, numéro de compte).
        self._criteres = ("", "", "")

    def demarrer(self) -> None:
        """Remplit l'écran à l'ouverture."""
        with self._erreurs_affichees():
            self._actualiser()

    # --- Clients ------------------------------------------------------------
    def rechercher(self, nom: str, email: str, numero_compte: str) -> None:
        """Recherche combinée ; sans critère, tous les clients sont affichés."""
        with self._erreurs_affichees():
            self._criteres = (nom, email, numero_compte)
            self._afficher_clients()

    def voir_client(self, client_id: int) -> None:
        """Affiche la fiche d'un client et ses comptes."""
        with self._erreurs_affichees():
            self._vue.afficher_client(*self._admin.detail_client(client_id))

    def modifier_client(
        self,
        client_id: int | None,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
    ) -> None:
        """Enregistre la fiche (le service valide les champs, EC5)."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(client_id, "un client")
            client = self._admin.modifier_client(
                choisi, nom=nom, prenom=prenom, email=email, telephone=telephone, adresse=adresse
            )
            self._actualiser()
            self._vue.afficher_client(*self._admin.detail_client(choisi))
            self._vue.afficher_succes(f"Client {client.nom_complet} mis à jour.")

    def supprimer_client(self, client_id: int | None) -> None:
        """Supprime un client et ses comptes, après confirmation."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(client_id, "un client")
            client, comptes = self._admin.detail_client(choisi)
            question = (
                f"Supprimer {client.nom_complet} et ses comptes ({len(comptes)}) ?\n"
                "Cette action est définitive."
            )
            if not self._vue.confirmer("Supprimer un client", question):
                return
            self._admin.supprimer_client(choisi)
            self._vue.effacer_client()
            self._vue.afficher_historique([])
            self._actualiser()
            self._vue.afficher_succes(f"Client {client.nom_complet} supprimé.")

    # --- Comptes ------------------------------------------------------------
    def voir_compte(self, compte_id: int) -> None:
        """Affiche l'historique d'un compte."""
        with self._erreurs_affichees():
            self._montrer_historique(compte_id)

    def bloquer_compte(self, compte_id: int | None) -> None:
        """Bloque un compte (RG7)."""
        with self._erreurs_affichees():
            self._admin.bloquer_compte(self._exiger_selection(compte_id, "un compte"))
            self._actualiser()
            self._vue.afficher_succes("Compte bloqué.")

    def debloquer_compte(self, compte_id: int | None) -> None:
        """Débloque un compte."""
        with self._erreurs_affichees():
            self._admin.debloquer_compte(self._exiger_selection(compte_id, "un compte"))
            self._actualiser()
            self._vue.afficher_succes("Compte débloqué.")

    def annuler_derniere_operation(self, compte_id: int | None) -> None:
        """Annule la dernière opération d'un compte, après confirmation (RG13)."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(compte_id, "un compte")
            question = "Annuler la dernière opération de ce compte ?"
            if not self._vue.confirmer("Annuler une opération", question):
                return
            annulation = self._admin.annuler_derniere_operation(choisi)
            self._actualiser()
            self._montrer_historique(choisi)
            self._vue.afficher_succes(
                f"Opération de {formater_montant(annulation.montant)} annulée."
            )

    def verser_interets(self) -> None:
        """Verse les intérêts annuels sur les comptes d'épargne, après confirmation."""
        with self._erreurs_affichees():
            question = (
                "Verser les intérêts de l'année sur tous les comptes ?\n"
                "Cela ne peut être fait qu'une fois par an."
            )
            if not self._vue.confirmer("Intérêts annuels", question):
                return
            versements = self._admin.verser_interets()
            self._actualiser()
            total = sum((v.montant for v in versements), Decimal("0.00"))
            self._vue.afficher_succes(
                f"{len(versements)} compte(s) rémunéré(s), {formater_montant(total)} versés."
            )

    # --- Session --------------------------------------------------------------
    def se_deconnecter(self) -> None:
        """Ferme la session et revient à l'écran de connexion."""
        with self._erreurs_affichees():
            self._auth.deconnecter()
            self._a_la_deconnexion()

    # --- Interne --------------------------------------------------------------
    def _actualiser(self) -> None:
        """Relit les clients, les comptes et les statistiques."""
        self._afficher_clients()
        proprietaires = {c.id: c.nom_complet for c in self._admin.lister_clients()}
        self._vue.afficher_comptes(self._admin.lister_comptes(), proprietaires)
        self._vue.afficher_statistiques(self._admin.statistiques())

    def _afficher_clients(self) -> None:
        nom, email, numero = self._criteres
        self._vue.afficher_clients(
            self._admin.rechercher_clients(
                nom=nom or None, email=email or None, numero_compte=numero or None
            )
        )

    def _montrer_historique(self, compte_id: int) -> None:
        comptes = [c for c in self._admin.lister_comptes() if c.id == compte_id]
        transactions = self._admin.historique_compte(compte_id)
        self._vue.afficher_historique(lignes_historique(transactions, comptes))
