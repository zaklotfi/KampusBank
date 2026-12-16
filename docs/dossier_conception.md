# Dossier de conception – KampusBank

Équipe : Zakaria, Abdallah, Oussama.

Ce dossier explique, pour chaque exigence EC1 à EC10, comment elle est respectée et où
la trouver dans le code.

## 1. Vue d'ensemble

KampusBank est une application de bureau. Un client gère ses comptes ; un administrateur
supervise les clients et les comptes. Un seul utilisateur est connecté à la fois.

| Sous-paquet | Rôle | Connaît |
|---|---|---|
| `domaine` | `User`, comptes, `Transaction`, exceptions | rien d'autre |
| `config` | lecture de `kampusbank.toml` | `domaine` (exceptions) |
| `persistance` | enregistrer et relire les données | `domaine`, `config` (MySQL) |
| `service` | règles de gestion | `domaine`, `persistance`, `config` |
| `ihm` | fenêtres et contrôleurs | `service`, `domaine` |
| `assemblage.py` | crée les objets et les relie | tout |

![Architecture en couches](uml/diagramme_architecture.png)

### Parcours d'une opération

Exemple : un client retire 50 €.

1. La vue `EcranClient` lit les champs et appelle `ControleurClient.retirer(...)`.
2. Le contrôleur convertit le texte avec `valider_montant` (RG17), puis appelle
   `OperationService.retirer`.
3. Le service vérifie la session (RG2) et les bornes (RG9), puis appelle `compte.debiter`,
   qui refuse un solde négatif ou un compte bloqué.
4. Le service enregistre le compte et la transaction en une seule fois avec
   `depot.enregistrer_operation` (RG12).
5. Le contrôleur demande à la vue de se mettre à jour et d'afficher un message de réussite.

Si une étape lève une `KampusBankError`, le contrôleur l'attrape et la vue affiche son
message. La saisie reste dans le formulaire, pour que l'utilisateur puisse la corriger.

## 2. EC1 – Découpage en couches

**Principe.** Les dépendances vont dans un seul sens : `ihm` → `service` → `persistance` →
`domaine`. Le domaine ne sait pas qu'il existe une fenêtre ou un fichier.

**Dans le code.**
- L'interface reçoit les services dans le constructeur de `Application`
  (`ihm/application.py`). Elle ne voit jamais le dépôt.
- L'interface utilise les classes du domaine pour *lire* des données (un solde, un IBAN) et
  les exceptions pour afficher les erreurs. Toute modification passe par un service.

**Preuve.** Deux tests lisent les `import` du code source et échouent si la règle est
cassée :
- `test_domaine_n_importe_ni_tkinter_ni_json` (`tests/test_contrats.py`) ;
- `test_ihm_n_importe_pas_la_persistance` (`tests/test_controleurs.py`).

## 3. EC2 – Hiérarchie de comptes

**Principe.** `CompteBancaire` est une classe abstraite. `CompteCourant`, `LivretA` et `PEL`
en héritent. Ajouter un type de compte, c'est écrire une sous-classe, et rien d'autre.

![Classes du domaine](uml/diagramme_domaine.png)

**Dans le code** (`domaine/compte.py`).
- Chaque sous-classe donne son code (`TYPE_CODE`) et son nom affiché (`LIBELLE`, renvoyé par
  la propriété `libelle_type`).
- `__init_subclass__` est appelé par Python à la création de chaque sous-classe : il
  l'inscrit dans le dictionnaire `TYPES_COMPTE`.
- `creer_compte(type_code, ...)` cherche la classe dans ce dictionnaire. Il remplace les
  tests du genre `if type == "PEL"`.

**Exemple : le `LivretJeune` de la démonstration.**

```python
class LivretJeune(CompteBancaire):
    TYPE_CODE = "LIVRET_JEUNE"
    LIBELLE = "Livret Jeune"

    @property
    def libelle_type(self) -> str:
        return self.LIBELLE
```

`CompteService.types_disponibles()` lit `TYPES_COMPTE`, et la liste
déroulante « Nouveau compte » affiche ce que ce service renvoie. Le nouveau type apparaît
donc sans modifier ni les services ni l'interface.

**Polymorphisme : les intérêts annuels.** `CompteBancaire.calculer_interets(taux)` rémunère
le solde, arrondi au centime. `CompteCourant` redéfinit la méthode et renvoie toujours 0. Le
service `AdminService.verser_interets()` appelle la méthode sur chaque compte sans savoir de
quel type il s'agit : il prend le taux du type dans la configuration (EC7) et laisse le
compte faire le calcul. Un `LivretJeune` serait rémunéré sans rien changer au service ; un
compte avec un calcul différent (plafond, paliers) n'aurait qu'à redéfinir la méthode. Les
intérêts créent une transaction `INTERETS`, sont refusés sur un compte bloqué (RG7) et ne
peuvent être versés qu'une fois par an (`InteretsDejaVersesError`). Tests dans
`tests/test_interets.py`.

**Preuve.** `test_registre_des_types_de_compte` et `test_compte_bancaire_est_abstrait`
(`tests/test_contrats.py`), `test_types_disponibles` (`tests/test_comptes.py`). À noter : le premier compare le registre à la liste exacte des
trois types. Si `LivretJeune` est ajouté pour de bon, il faut aussi l'ajouter à ce test.

## 4. EC3 – Encapsulation

**Principe.** Personne ne modifie un solde directement : il faut passer par `crediter` ou
`debiter`, qui vérifient les règles.

**Dans le code** (`domaine/compte.py`).
- Les attributs sont préfixés par `_` : `_solde`, `_statut`, `_iban`...
- Ils sont exposés par des `@property` sans setter. `compte.solde = 1000` lève une
  `AttributeError`.
- `crediter` et `debiter` refusent un compte bloqué (`CompteBloqueError`, RG7) et un montant
  nul ou négatif. `debiter` refuse aussi de rendre le solde négatif
  (`SoldeInsuffisantError`).
- `Transaction` est une `dataclass(frozen=True)` : l'historique ne peut pas être modifié
  après coup.
- `User` protège son identifiant, son rôle et le hash du mot de passe. Le rôle
  administrateur ne peut pas être changé après la création.

**Preuve.** `test_transaction_immuable` (`tests/test_contrats.py`),
`test_le_solde_ne_peut_pas_etre_modifie_directement`,
`test_debiter_plus_que_le_solde_est_refuse` et `test_compte_bloque_ni_debit_ni_credit`
(`tests/test_domaine.py`).

## 5. EC4 – Exceptions métier

**Principe.** Une règle violée lève une exception précise. Toutes dérivent de
`KampusBankError`, donc l'interface n'a qu'un seul type d'erreur à attraper.

**Dans le code.**
- `domaine/exceptions.py` contient la hiérarchie, classée par thème : validation,
  authentification, comptes, technique.
- `ihm/controleurs/base.py` contient le seul endroit de l'interface qui attrape les erreurs
  métier :

```python
@contextmanager
def _erreurs_affichees(self) -> Iterator[None]:
    try:
        yield
    except KampusBankError as erreur:
        self._vue.afficher_erreur(str(erreur) or type(erreur).__name__)
```

Chaque action de contrôleur s'écrit dans un bloc `with self._erreurs_affichees():`. Cela
évite de recopier le même `try/except` dans une vingtaine de méthodes.

**Et les bugs ?** Une erreur qui n'est pas une `KampusBankError` n'est pas attrapée par les
contrôleurs. `Application._erreur_inattendue` écrit la trace complète dans la console et
prévient l'utilisateur. Un bug n'est donc jamais masqué.

**Preuve** (`tests/test_controleurs.py`). `test_toute_erreur_metier_est_affichee`,
`test_un_bug_n_est_pas_masque`, et `test_aucun_except_vide`, qui parcourt le code de l'IHM.

## 6. EC5 – Validation centralisée

**Principe.** Les règles RG14 à RG17 sont écrites une seule fois, dans
`service/validation.py`.

| Fonction | Règle | Utilisée par |
|---|---|---|
| `valider_email` | RG14 | inscription, profil, fiche client (admin) |
| `valider_telephone` | RG15 | inscription, profil, fiche client (admin) |
| `valider_mot_de_passe` | RG16 | inscription, profil |
| `valider_montant` | RG17 | opérations |
| `valider_obligatoire` | champ non vide | inscription, profil, fiche client (admin) |

Chaque fonction renvoie la valeur nettoyée ou lève une `ValidationError`. L'unicité de
l'email demande de lire les données : elle est donc vérifiée dans les services.

**Ce que l'interface vérifie elle-même.** Uniquement ce qui tient au formulaire et que le
service ne peut pas voir : un texte qui n'est pas une date (`lire_date`), deux saisies de mot
de passe différentes (`verifier_confirmation`), aucune ligne choisie dans un tableau. Ce ne
sont pas des règles de gestion.

**Preuve.** `tests/test_validation.py`.

## 7. EC6 – Persistance isolée

**Principe.** Les services ne connaissent que la classe abstraite `Depot`
(`persistance/depot.py`). On change de stockage sans toucher aux services.

| Implémentation | Usage |
|---|---|
| `DepotMemoire` | tests rapides des services |
| `DepotJson` | stockage par défaut |
| `DepotMySQL` | option, choisie dans `kampusbank.toml` |

**Virement atomique (RG11).** `OperationService` vérifie tout avant de toucher aux soldes :
si une condition échoue, aucun des deux comptes ne change. Ensuite, `enregistrer_operation(comptes, transactions)` enregistre tout
ou rien :
- en JSON, on écrit un fichier temporaire, puis `os.replace` remplace l'ancien fichier d'un
  seul coup. Une coupure au milieu de l'écriture laisse l'ancien fichier intact ;
- en MySQL, tout se passe dans une seule transaction SQL.

**Fidélité des données.** Les montants sont enregistrés en texte (`"12.50"`) et relus avec
`Decimal`, jamais en `float`. Les dates sont au format ISO 8601.

**Choix du dépôt.** `construire_depot` dans `assemblage.py` est le seul endroit qui choisit
l'implémentation.

**Preuve.** `tests/test_depot_commun.py` fait passer les mêmes tests à tous les dépôts. La
partie MySQL est ignorée, sauf si la variable `KAMPUSBANK_MYSQL_TEST=1` est définie.

## 8. EC7 – Configuration externalisée

**Principe.** Ce qui peut changer d'une installation à l'autre est dans `kampusbank.toml`.

| Section | Contenu |
|---|---|
| `[persistance]` | type de stockage, fichier de données |
| `[securite]` | nombre d'échecs et durée du blocage (RG3) |
| `[interets]` | taux annuels en %, par type de compte (facultatif, absent = 0 %) |
| `[admin_initial]` | administrateur créé au premier lancement |
| `[mysql]` | connexion MySQL, si elle est utilisée |

**Dans le code** (`config/config.py`). `charger_config` lit le fichier avec `tomllib` et
renvoie un objet `Config` immuable. Un fichier absent, une clé manquante ou un mauvais type
lève une `ConfigurationError` qui nomme le problème. Les autres modules reçoivent `Config` et
ne lisent jamais le fichier.

**Choix assumé.** Les bornes des opérations (1 € et 1 000 €) sont des constantes nommées dans
`service/operation_service.py` : ce sont des règles de la banque (RG8 à RG10), pas des
réglages, et l'exigence EC7 ne les cite pas.

**Limite connue.** Le mot de passe initial de l'administrateur est en clair dans le fichier
TOML. Il est haché dès la création du compte, mais il faut le changer sur une vraie
installation.

**Preuve.** `tests/test_config.py`.

## 9. EC8 – Interface séparée du métier (MVC)

**Principe.** Trois rôles séparés :

| Rôle | Où | Responsabilité |
|---|---|---|
| Modèle | `domaine`, `service` | données et règles |
| Vue | `ihm/vues/` | afficher, lire les saisies |
| Contrôleur | `ihm/controleurs/` | appeler les services, dire à la vue quoi montrer |

| Écran (vue) | Contrôleur |
|---|---|
| `EcranConnexion` | `ControleurConnexion` |
| `EcranInscription` | `ControleurInscription` |
| `EcranClient` | `ControleurClient` |
| `EcranAdmin` | `ControleurAdmin` |

**Comment ils se parlent.**
- La vue reçoit son contrôleur et lui transmet des textes bruts : `"12,50"`, `"01/02/2003"`.
- Le contrôleur ne connaît pas tkinter. Il ne connaît qu'une interface, décrite par un
  `Protocol` (`Vue`, `VueClient`, `VueAdmin`) : la liste des méthodes d'affichage. En test,
  une fausse vue qui a les mêmes méthodes suffit.
- `Application` crée chaque couple vue + contrôleur et passe d'un écran à l'autre.

**Autres fichiers.**
- `presentation.py` : mise en forme des montants et des dates, lignes d'historique, évolution
  du solde. Ce sont des fonctions sans fenêtre, donc faciles à tester.
- `export_csv.py` : export du relevé.
- `vues/theme.py` : toutes les couleurs et polices. `vues/composants.py` : formulaire,
  tableau et liste déroulante communs à tous les écrans.

**Deux points délicats.**
- *Un virement donne deux transactions* (RG11), qui citent toutes les deux les deux comptes.
  La fonction `variation` calcule l'effet d'une transaction sur un compte donné : « émis » ne
  compte que pour la source, « reçu » que pour le destinataire. Sans elle, chaque virement
  serait affiché deux fois.
- *Le graphique du solde* n'a pas besoin de données en plus : `evolution_solde` part du solde
  actuel et remonte le temps en retirant chaque variation. Il est dessiné avec un simple
  `tk.Canvas`.

**Preuve.** `test_controleurs_n_importent_pas_tkinter`, et tout `tests/test_controleurs.py`,
qui s'exécute sans ouvrir de fenêtre.

## 10. EC9 – Tests automatisés

**Principe.** Chaque règle de gestion a au moins un test. La correspondance règle → test est
la matrice de [TACHES.md](TACHES.md).

**Indépendance des tests.**
- Chaque test reçoit des objets neufs grâce aux *fixtures* de `tests/conftest.py`.
- Les tests écrivent dans `tmp_path`, jamais dans le vrai fichier de données.
- L'heure est injectée (`horloge=`) : on teste le blocage de 15 minutes sans attendre.

**Tester l'interface sans les services.** `tests/faux_services.py` contient des services
bidon. Leur risque est de ne plus ressembler aux vrais :
`test_services_bidon_ont_les_memes_signatures` compare donc leurs méthodes à celles des
vrais services et échoue au moindre écart.

**Limite.** Les vues tkinter ne sont pas couvertes par `pytest`, car la CI n'a pas d'écran.
Elles contiennent le moins de logique possible et se vérifient à la main avec
`python -m outils.demo_ihm`.

**Intégration continue.** À chaque push, GitHub lance `ruff`, `mypy` et `pytest` sous Python
3.12 et 3.13 (`.github/workflows/ci.yml`).

## 11. EC10 – Lisibilité

- **Style** : PEP 8, vérifié par `ruff`.
- **Types** : annotations partout, vérifiées par `mypy` en mode strict.
- **Documentation** : chaque module et chaque classe publique a une docstring, qui cite la
  règle concernée (RG ou EC).
- **Vocabulaire** : noms en français, les mêmes que dans le cahier des charges.

## 12. Autres choix de conception

**Injection des dépendances.** Chaque service reçoit le dépôt et la session dans son
constructeur. `assemblage.py` les crée et les relie, sans bibliothèque. C'est ce qui permet
de remplacer un vrai dépôt par `DepotMemoire` dans les tests.

**Session partagée.** Un seul objet `Session` garde l'utilisateur connecté. Les services
appellent `exiger_connexion` ou `exiger_admin` (RG2). Le contrôle d'accès est donc dans les
services : cacher un bouton ne suffirait pas. La fonction `compte_du_client`
(`service/acces.py`) vérifie aussi qu'un client n'agit que sur ses propres comptes.

**Annulation (RG13).** Annuler n'efface rien : l'argent repart dans l'autre sens et une
transaction `ANNULATION` est ajoutée. Une annulation ne s'annule pas. Pour un virement, cette
transaction garde le compte source et le compte destinataire. La propriété
`Transaction.comptes_concernes_ids` donne les comptes touchés par chaque opération, ce qui fait
apparaître l'annulation dans l'historique des deux clients (test
`test_annulation_d_un_virement_visible_sur_les_deux_comptes`).

**Messages de connexion.** Le message est le même pour un email inconnu et pour un mauvais
mot de passe, afin de ne pas révéler qui est inscrit.

**« Somme totale des dépôts ».** Cette statistique du cahier des charges peut se lire de deux
façons : l'argent que les clients ont confié à la banque (au sens bancaire, les « dépôts »
sont la somme des soldes), ou le total des opérations de dépôt. Nous affichons les deux :
« Somme totale des dépôts » pour les soldes, et « Dépôts effectués » pour les opérations
`DEPOT`, sans les dépôts annulés par un administrateur (RG13). Tests :
`test_statistiques_depots_effectues` et `test_statistiques_sans_les_depots_annules`.

## Annexes

- [Diagramme de classes complet](uml/diagramme_classes_complet.png)
- [Cas d'utilisation client](uml/cas_utilisation_client.png) et
  [administrateur](uml/cas_utilisation_admin.png)
- Schéma MySQL : `docs/mcd_mld.md` (arrive avec le bloc C)
