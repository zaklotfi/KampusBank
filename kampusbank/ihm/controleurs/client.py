"""Contrôleur de l'espace client (O2)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Protocol

from kampusbank.domaine import CompteBancaire, TypeTransaction, User
from kampusbank.domaine.exceptions import ValidationError
from kampusbank.ihm.controleurs.base import Controleur, Vue
from kampusbank.ihm.controleurs.connexion import verifier_confirmation
from kampusbank.ihm.export_csv import ecrire_releve
from kampusbank.ihm.presentation import (
    LigneHistorique,
    PointSolde,
    evolution_solde,
    formater_montant,
    lignes_historique,
    lire_date_facultative,
)
from kampusbank.service import AuthService, CompteService, OperationService
from kampusbank.service.validation import valider_montant


class VueClient(Vue, Protocol):
    """Ce que le contrôleur demande à la vue de l'espace client."""

    def afficher_profil(self, user: User) -> None:
        """Affiche les informations personnelles."""

    def afficher_types_compte(self, types: dict[str, str]) -> None:
        """Remplit la liste des types de compte (code -> libellé)."""

    def afficher_comptes(self, comptes: Sequence[CompteBancaire]) -> None:
        """Affiche la liste des comptes."""

    def afficher_detail(self, compte: CompteBancaire, points: Sequence[PointSolde]) -> None:
        """Affiche un compte et l'évolution de son solde."""

    def effacer_detail(self) -> None:
        """Vide le détail (plus aucun compte choisi)."""

    def afficher_historique(self, lignes: Sequence[LigneHistorique]) -> None:
        """Affiche les lignes d'historique."""

    def vider_operations(self) -> None:
        """Vide les champs de saisie des opérations."""

    def demander_fichier_csv(self) -> Path | None:
        """Demande où enregistrer le relevé. None si l'utilisateur annule."""


class ControleurClient(Controleur[VueClient]):
    """Comptes, opérations, historique et profil du client connecté."""

    def __init__(
        self,
        user: User,
        auth: AuthService,
        comptes: CompteService,
        operations: OperationService,
        a_la_deconnexion: Callable[[], None],
        convertir_montant: Callable[[str], Decimal] = valider_montant,
    ) -> None:
        self._user = user
        self._auth = auth
        self._comptes = comptes
        self._operations = operations
        self._a_la_deconnexion = a_la_deconnexion
        # RG17 reste dans service/validation.py (EC5) ; injecté pour les tests.
        self._convertir_montant = convertir_montant
        self._lignes: list[LigneHistorique] = []

    def demarrer(self) -> None:
        """Remplit l'écran à l'ouverture."""
        with self._erreurs_affichees():
            self._vue.afficher_profil(self._user)
            self._vue.afficher_types_compte(self._comptes.types_disponibles())
            self._actualiser()

    # --- Comptes ------------------------------------------------------------
    def voir_compte(self, compte_id: int) -> None:
        """Affiche le détail d'un compte et le graphique de son solde."""
        with self._erreurs_affichees():
            self._montrer_detail(compte_id)

    def ouvrir_compte(self, type_code: str | None) -> None:
        """Ouvre un compte du type choisi."""
        with self._erreurs_affichees():
            if type_code is None:
                raise ValidationError("Choisissez d'abord un type de compte.")
            compte = self._comptes.ouvrir_compte(type_code)
            self._actualiser()
            self._montrer_detail(compte.id)
            self._vue.afficher_succes(f"{compte.libelle_type} ouvert : {compte.iban}")

    def supprimer_compte(self, compte_id: int | None) -> None:
        """Supprime un compte après confirmation (le service vérifie RG6)."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(compte_id, "un compte")
            compte = self._comptes.detail_compte(choisi)
            question = f"Supprimer le compte {compte.libelle_type}\n{compte.iban} ?"
            if not self._vue.confirmer("Supprimer un compte", question):
                return
            self._comptes.supprimer_compte(choisi)
            self._vue.effacer_detail()
            self._actualiser()
            self._vue.afficher_succes("Compte supprimé.")

    # --- Opérations ---------------------------------------------------------
    def deposer(self, compte_id: int | None, montant: str, libelle: str) -> None:
        """Dépôt (RG8)."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(compte_id, "un compte")
            operation = self._operations.deposer(choisi, self._convertir_montant(montant), libelle)
            self._operation_reussie(f"Dépôt de {formater_montant(operation.montant)} effectué.")

    def retirer(self, compte_id: int | None, montant: str, libelle: str) -> None:
        """Retrait (RG9)."""
        with self._erreurs_affichees():
            choisi = self._exiger_selection(compte_id, "un compte")
            operation = self._operations.retirer(choisi, self._convertir_montant(montant), libelle)
            self._operation_reussie(f"Retrait de {formater_montant(operation.montant)} effectué.")

    def virer(
        self, source_id: int | None, destination_id: int | None, montant: str, libelle: str
    ) -> None:
        """Virement entre deux comptes du client (RG10)."""
        with self._erreurs_affichees():
            source = self._exiger_selection(source_id, "le compte à débiter")
            destination = self._exiger_selection(destination_id, "le compte à créditer")
            emis, _ = self._operations.virer(
                source, destination, self._convertir_montant(montant), libelle
            )
            self._operation_reussie(f"Virement de {formater_montant(emis.montant)} effectué.")

    def virer_par_iban(
        self, source_id: int | None, iban: str, montant: str, libelle: str
    ) -> None:
        """Virement vers un autre client, désigné par son IBAN (RG10)."""
        with self._erreurs_affichees():
            source = self._exiger_selection(source_id, "le compte à débiter")
            emis, _ = self._operations.virer_par_iban(
                source, iban.strip().upper(), self._convertir_montant(montant), libelle
            )
            self._operation_reussie(f"Virement de {formater_montant(emis.montant)} effectué.")

    # --- Historique ---------------------------------------------------------
    def filtrer_historique(
        self, compte_id: int | None, type: TypeTransaction | None, debut: str, fin: str
    ) -> None:
        """Affiche l'historique filtré. Un filtre vide est ignoré."""
        with self._erreurs_affichees():
            jour_debut = lire_date_facultative(debut, "du")
            jour_fin = lire_date_facultative(fin, "au")
            if jour_debut and jour_fin and jour_debut > jour_fin:
                raise ValidationError("La date de début doit être avant la date de fin.")
            transactions = self._operations.historique(
                compte_id=compte_id,
                type=type,
                debut=datetime.combine(jour_debut, time.min) if jour_debut else None,
                # le dernier jour est compris en entier
                fin=datetime.combine(jour_fin, time.max) if jour_fin else None,
            )
            comptes = self._comptes.lister_mes_comptes()
            if compte_id is not None:
                comptes = [c for c in comptes if c.id == compte_id]
            self._lignes = lignes_historique(transactions, comptes)
            self._vue.afficher_historique(self._lignes)

    def exporter_csv(self) -> None:
        """Enregistre en CSV les lignes affichées."""
        with self._erreurs_affichees():
            if not self._lignes:
                raise ValidationError("Il n'y a aucune opération à exporter.")
            chemin = self._vue.demander_fichier_csv()
            if chemin is None:
                return
            try:
                ecrire_releve(chemin, self._lignes)
            except OSError as erreur:
                self._vue.afficher_erreur(f"Impossible d'écrire le fichier : {erreur.strerror}")
                return
            self._vue.afficher_succes(f"Relevé enregistré : {chemin.name}")

    # --- Profil et session --------------------------------------------------
    def modifier_profil(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        mot_de_passe: str,
        confirmation: str,
    ) -> None:
        """Met à jour le profil. Un mot de passe vide reste inchangé."""
        with self._erreurs_affichees():
            verifier_confirmation(mot_de_passe, confirmation)
            self._user = self._auth.modifier_profil(
                nom=nom,
                prenom=prenom,
                email=email,
                telephone=telephone,
                adresse=adresse,
                mot_de_passe=mot_de_passe or None,
            )
            self._vue.afficher_profil(self._user)
            self._vue.afficher_succes("Profil mis à jour.")

    def se_deconnecter(self) -> None:
        """Ferme la session et revient à l'écran de connexion."""
        with self._erreurs_affichees():
            self._auth.deconnecter()
            self._a_la_deconnexion()

    # --- Interne --------------------------------------------------------------
    def _actualiser(self) -> None:
        """Relit les comptes et l'historique complet."""
        comptes = self._comptes.lister_mes_comptes()
        self._vue.afficher_comptes(comptes)
        self._lignes = lignes_historique(self._operations.historique(), comptes)
        self._vue.afficher_historique(self._lignes)

    def _montrer_detail(self, compte_id: int) -> None:
        compte = self._comptes.detail_compte(compte_id)
        transactions = self._operations.historique(compte_id=compte_id)
        self._vue.afficher_detail(compte, evolution_solde(compte, transactions))

    def _operation_reussie(self, message: str) -> None:
        self._vue.vider_operations()
        self._vue.effacer_detail()
        self._actualiser()
        self._vue.afficher_succes(message)
