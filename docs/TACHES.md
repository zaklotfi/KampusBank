# Répartition des tâches – KampusBank

Équipe : **Zakaria**, **Abdallah**, **Oussama**.

Chaque tâche est faite sur sa propre branche, avec ses propres tests. Une case
cochée veut dire que c'est fusionné dans `main` et que la CI est verte.

> **Une seule dépendance à surveiller** : `crediter` / `debiter` (Zakaria, tâche Z1).
> Les services de Zakaria et d'Abdallah s'en servent dans leurs vrais tests,
> donc Z1 passe en premier (objectif : fin de la première semaine).

---

## Zakaria – Domaine + comptes et opérations (blocs A et D2)

Branches : `bloc-a-domaine`, puis `bloc-d2-operations`

### Jalon 1 et 2
- [ ] **Z1 – `crediter` / `debiter` / `bloquer` / `debloquer`** (`domaine/compte.py`)
  - solde jamais négatif → `SoldeInsuffisantError` (EC3)
  - compte bloqué → `CompteBloqueError`, en débit ET en crédit (RG7)
- [ ] **Z2 – `generer_iban`** : format `FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX`, unique (RG4)
- [ ] **Z3 – `CompteService`** : `types_disponibles`, `lister_mes_comptes`, `detail_compte`,
      `ouvrir_compte` (RG5), `supprimer_compte` seulement si solde = 0,00 € (RG6)
- [ ] **Z4 – `OperationService`** :
  - `deposer` : 1 € minimum (RG8)
  - `retirer` : entre 1 € et 1 000 €, solde jamais négatif (RG9)
  - `virer` et `virer_par_iban` : atomique, produit EMIS + RECU (RG10, RG11)
  - chaque opération passe par `depot.enregistrer_operation` (RG12)
- [ ] **Z5 – `historique`** filtré par compte, type et période
- [ ] **Tests** : `tests/test_domaine.py`, `tests/test_comptes.py`, `tests/test_operations.py`

### Pour impressionner
- [ ] **Tests aux limites avec `@pytest.mark.parametrize`** : 0,99 € / 1,00 € / 1 000,00 € / 1 000,01 €, en un seul test lisible.
- [ ] **Démo EC2 en direct** : pendant la présentation, ajouter un type de compte
      `LivretJeune` en 5 lignes, sans toucher ni aux services ni à l'IHM, et montrer
      qu'il apparaît tout seul dans la liste. C'est la meilleure preuve possible de l'exigence EC2.

---

## Abdallah – Validation, config, persistance, auth et admin (blocs B, C et D1)

Branches : `bloc-b-validation`, `bloc-c-persistance`, `bloc-d1-auth-admin`

### Jalon 1
- [ ] **A1 – `service/validation.py`** : email (RG14), téléphone (RG15), mot de passe (RG16),
      montant (RG17), champ obligatoire. Écrites une seule fois (EC5).
- [ ] **A2 – `service/securite.py`** : hachage et vérification bcrypt (RG1)
- [ ] **A3 – `config/config.py`** : `charger_config` avec `tomllib`, `ConfigurationError` si
      le fichier manque ou est incomplet (EC7)
- [ ] **A4 – `Session.exiger_connexion` / `exiger_admin`** (RG2)
- [ ] **A5 – `AuthService`** : `inscrire` (email unique), `connecter` avec blocage après
      5 échecs pendant 15 min, valeurs lues dans la config (RG3), `deconnecter`,
      `modifier_profil`, `creer_admin_initial`

### Jalon 3
- [ ] **A6 – `DepotJson`** : `Decimal` enregistrés en texte, dates en ISO, écriture dans un fichier
      temporaire puis `os.replace` (RG11)
- [ ] **A7 – `AdminService`** : clients (lister, détail, modifier, supprimer), recherche
      combinée nom + email + n° de compte, blocage de compte, historique,
      `annuler_derniere_operation` (RG13), statistiques
- [ ] **A8 – Jeu de démo** `data/demo.json` : 1 admin, 5 clients, 10 comptes, 30 transactions
- [ ] **Tests** : `tests/test_validation.py`, `tests/test_config.py`, `tests/test_auth.py`,
      `tests/test_depot_json.py`, `tests/test_admin.py`

### Pour impressionner
- [ ] **Persistance MySQL** (`DepotMySQL` + script SQL + MCD/MLD). C'est l'option du cahier des charges.
- [ ] **Les mêmes tests sur les deux dépôts** : une fixture paramétrée fait tourner
      `test_depot_*.py` sur `DepotMemoire`, `DepotJson` (et `DepotMySQL`). C'est la preuve
      par les tests que les dépôts sont interchangeables (EC6).
- [ ] **Test du blocage RG3 avec une horloge fixée** : on injecte `horloge=` pour avancer de
      15 minutes sans attendre (déjà prévu dans les constructeurs).

---

## Oussama – Interface Tkinter + documentation (blocs E et F)

Branches : `bloc-e-ihm`, `bloc-f-docs`

### Jalon 1 et 2
- [ ] **O1 – Fenêtres connexion et inscription** (vue + contrôleur)
- [ ] **O2 – Espace client** : tableau de bord, profil, comptes (ouvrir, supprimer),
      dépôt, retrait, virement, historique avec filtres, déconnexion
- [ ] **O3 – Affichage des erreurs** : le contrôleur attrape `KampusBankError` et la vue
      affiche le message (EC4). Aucun `except:` vide.

### Jalon 3
- [ ] **O4 – Espace admin** : liste et recherche de clients, détail, modification,
      suppression avec confirmation, comptes, blocage, annulation, statistiques

### Jalon 4
- [ ] **O5 – Diagramme de classes UML** en Mermaid ou PlantUML dans `docs/`, versionné avec le code
- [ ] **O6 – Dossier de conception** (5 à 10 pages) : pour chaque exigence EC1 à EC10,
      comment elle est respectée et dans quels fichiers
- [ ] **Tests** : `tests/test_controleurs.py` avec des services bidon (pas de fenêtre ouverte)

> Pour commencer tout de suite, sans attendre les services : écrire une classe
> `FauxOperationService` qui a les mêmes méthodes et renvoie des données fixes.

### Pour impressionner
- [ ] **Graphique de l'évolution du solde** dessiné avec un `tk.Canvas`, sans bibliothèque
      en plus. Ça impressionne pendant la démo.
- [ ] **Thème `ttk`** soigné (même police et mêmes couleurs partout) et touche Entrée
      pour valider les formulaires.
- [ ] **Export du relevé en CSV** depuis l'historique.

---

## Tous ensemble

- [ ] **Intégration** (`assemblage.py`) : brancher `DepotJson` dans les services et les
      services dans l'IHM, puis lancer l'application de bout en bout.
- [ ] **Matrice RG → test** (tableau ci-dessous), à remplir au fil de l'eau.
- [ ] **Relecture croisée** avant la présentation : chacun relit le bloc d'un autre et
      doit pouvoir l'expliquer (c'est dans la grille d'évaluation).
- [ ] **Scénario de démo** écrit à l'avance (5 minutes) : inscription → dépôt → virement
      par IBAN → retrait refusé à 1 000,01 € → connexion admin → annulation →
      statistiques → ajout en direct du `LivretJeune`.

### La CI GitHub (déjà en place)

À chaque push, GitHub lance `ruff`, `mypy` et `pytest` avec le taux de couverture
(voir l'onglet *Actions* du dépôt et le badge du README). Règle : **on ne fusionne pas
dans `main` si la CI est rouge**. Au jalon 4, on montre au prof l'historique des CI vertes.

---

## Matrice de traçabilité RG → test

| Règle | Responsable | Fichier de test | Fait |
|---|---|---|---|
| RG1 – mots de passe hachés | Abdallah | `test_auth.py` | ☐ |
| RG2 – contrôle d'accès | Abdallah | `test_auth.py`, `test_admin.py` | ☐ |
| RG3 – blocage après 5 échecs | Abdallah | `test_auth.py` | ☐ |
| RG4 – IBAN généré et unique | Zakaria | `test_domaine.py` | ☐ |
| RG5 – plusieurs comptes | Zakaria | `test_comptes.py` | ☐ |
| RG6 – suppression si solde 0 | Zakaria | `test_comptes.py` | ☐ |
| RG7 – compte bloqué | Zakaria | `test_domaine.py`, `test_operations.py` | ☐ |
| RG8 – dépôt ≥ 1 € | Zakaria | `test_operations.py` | ☐ |
| RG9 – retrait 1 € à 1 000 € | Zakaria | `test_operations.py` | ☐ |
| RG10 – virement | Zakaria | `test_operations.py` | ☐ |
| RG11 – virement atomique | Zakaria | `test_operations.py` | ☐ |
| RG12 – historique | Zakaria | `test_operations.py` | ☐ |
| RG13 – annulation | Abdallah | `test_admin.py` | ☐ |
| RG14 – email | Abdallah | `test_validation.py` | ☐ |
| RG15 – téléphone | Abdallah | `test_validation.py` | ☐ |
| RG16 – mot de passe | Abdallah | `test_validation.py` | ☐ |
| RG17 – montants | Abdallah | `test_validation.py` | ☐ |
