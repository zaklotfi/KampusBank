# KampusBank

[![CI](https://github.com/zaklotfi/KampusBank/actions/workflows/ci.yml/badge.svg)](https://github.com/zaklotfi/KampusBank/actions/workflows/ci.yml)

Application de gestion bancaire en Python (Tkinter, JSON, MySQL en option).

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Tests et vérifications

```bash
pytest --cov=kampusbank
mypy
ruff check .
```

Ces trois vérifications tournent aussi automatiquement sur GitHub à chaque push (onglet *Actions*).

## Lancement

Pour partir avec les données de démo (1 admin, 5 clients, 10 comptes, 30 opérations) :

```bash
cp data/demo.json data/kampusbank.json
python -m kampusbank.assemblage
```

Sans cette copie, l'application démarre vide avec seulement l'administrateur de `kampusbank.toml`.

Comptes de démo :

| Rôle | Mail | Mot de passe |
|---|---|---|
| Admin | `admin@kampusbank.fr` | `Admin1234` |
| Client | `yasmine.benali@exemple.fr` (ou `lucas.martin`, `linh.nguyen`, `moussa.diallo`, `camille.lefebvre` @exemple.fr) | `Demo1234` |

Sur Mac avec Python de Homebrew, Tkinter s'installe à part : `brew install python-tk@3.12`.

Pour essayer seulement l'interface, avec des données fictives (rien n'est enregistré) :

```bash
python -m outils.demo_ihm
```

Comptes : `alice@test.fr`, `bob@test.fr` ou `admin@test.fr`, mot de passe `Demo1234`.

## Présentation

Les diapos de l'oral, à ouvrir directement dans le navigateur : **https://zaklotfi.github.io/KampusBank/presentation/Presentation_KampusBank.html**

Touches : → et ← pour avancer, F plein écran, P notes de l'orateur. Le fichier est aussi dans [docs/presentation](docs/presentation/Presentation_KampusBank.html) (il marche sans internet une fois téléchargé).

## Aperçu

| Connexion | Tableau de bord client |
|---|---|
| ![Connexion](docs/captures/1_connexion.png) | ![Tableau de bord](docs/captures/3_client_tableau.png) |
| **Opérations** | **Statistiques (admin)** |
| ![Opérations](docs/captures/4_client_operations.png) | ![Statistiques](docs/captures/7_admin_stats.png) |

## Organisation du code

| Dossier | Rôle | Bloc |
|---|---|---|
| `kampusbank/domaine/` | `User`, comptes, `Transaction`, enums, exceptions | A |
| `kampusbank/config/` | lecture de `kampusbank.toml` | B |
| `kampusbank/service/validation.py`, `securite.py` | RG14 à RG17, bcrypt | B |
| `kampusbank/persistance/` | `Depot` (abstrait), `DepotJson`, `DepotMemoire` | C |
| `kampusbank/service/auth_service.py`, `admin_service.py`, `session.py` | connexion, admin | D1 |
| `kampusbank/service/compte_service.py`, `operation_service.py` | comptes, opérations | D2 |
| `kampusbank/ihm/` | vues et contrôleurs Tkinter | E |
| `docs/` | UML, dossier de conception | F |
| `kampusbank/assemblage.py` | branchement de tout | tous |

## Répartition

Le détail des tâches de chacun, les bonus et la matrice RG → test sont dans [docs/TACHES.md](docs/TACHES.md).
Le déroulé de la démonstration pour l'oral est dans [docs/SCENARIO_DEMO.md](docs/SCENARIO_DEMO.md).

| Membre | Blocs | Contenu |
|---|---|---|
| Zakaria | A + D2 | domaine (comptes, `crediter`/`debiter`, IBAN), services comptes et opérations |
| Abdallah | B + C + D1 | validation, bcrypt, config, `DepotJson` + jeu de démo, services auth et admin |
| Oussama | E + F | IHM Tkinter (MVC), diagramme UML, dossier de conception |
| Tous | — | `assemblage.py`, relecture croisée, présentation |

## Règles du groupe

1. **Les contrats sont gelés.** Les signatures des fichiers déjà écrits (exceptions,
   constructeurs, `Depot`, méthodes des services) ne changent pas sans prévenir
   tout le groupe. On peut **ajouter** des choses librement.
2. **Chacun teste son bloc tout seul** : les services se testent avec `DepotMemoire`,
   pas avec le JSON ; l'IHM peut utiliser des services bidon.
3. Chaque `raise NotImplementedError("Bloc X : ...")` indique qui doit le remplir.
4. Une branche par bloc (`bloc-a-domaine`, `bloc-c-persistance`...), fusionnée quand
   `pytest` et `mypy` passent.
5. Un fichier de test par bloc : `tests/test_domaine.py`, `tests/test_validation.py`,
   `tests/test_depot_json.py`, `tests/test_auth.py`, `tests/test_operations.py`...
