# Scénario de démonstration – KampusBank

Environ 10 minutes. Chaque étape dit quoi faire, ce qu'on doit voir et la règle qu'on montre.
Les chiffres viennent de `data/demo.json`.

## Avant l'oral

```bash
cp data/demo.json data/kampusbank.json
python -m pytest -q
python -m kampusbank.assemblage
```

Garder un terminal ouvert avec le résultat de `pytest` (336 tests réussis) : c'est la preuve
que chaque règle est testée (EC9).

Pour recommencer la démo depuis le début, refaire la copie de `demo.json`.

| Rôle | Mail | Mot de passe |
|---|---|---|
| Admin | `admin@kampusbank.fr` | `Admin1234` |
| Cliente | `yasmine.benali@exemple.fr` | `Demo1234` |
| Client | `lucas.martin@exemple.fr` | `Demo1234` |

## 1. Connexion et sécurité (2 min)

1. Se connecter avec `yasmine.benali@exemple.fr` et un **mauvais** mot de passe.
   On voit un message qui ne dit pas si c'est l'email ou le mot de passe qui est faux.
2. Expliquer **RG3** sans le faire en direct : au 5ᵉ échec, le compte est bloqué 15 minutes.
   Les deux valeurs sont dans `kampusbank.toml` (EC7).
3. Se connecter avec le bon mot de passe `Demo1234`.
   Le mot de passe n'est jamais stocké : ouvrir `data/kampusbank.json` et montrer le hash
   bcrypt (**RG1**).

## 2. Espace client : Yasmine (4 min)

**Tableau de bord.** Deux comptes : compte courant (462,26 €) et Livret A (1 491,71 €).

1. **Ouvrir un compte** : choisir « PEL » dans « Nouveau compte », cliquer sur Ouvrir.
   Un IBAN `FR76-KPBK-…` est généré (**RG4**). Le solde est à 0,00 €.
2. **Supprimer ce PEL** tout de suite : c'est accepté car le solde vaut 0 € (**RG6**).
3. Onglet **Opérations** :
   - Dépôt de `0,50` sur le compte courant → refusé, minimum 1 € (**RG8**).
   - Dépôt de `12,345` → refusé, 2 décimales au maximum (**RG17**).
   - Retrait de `1500` → refusé, 1 000 € maximum par retrait (**RG9**).
   - Virement de `100` du compte courant vers le Livret A → accepté (**RG10**).
   - Virement vers un autre client, IBAN de Lucas `FR76-KPBK-0000-0000-0000-7004-011`,
     montant `20` → accepté.
4. Onglet **Historique** : filtrer par type « Virement émis ». Le virement apparaît
   (**RG11**, **RG12**). Montrer **Exporter en CSV**.
5. Se déconnecter.

## 3. Espace administrateur (3 min)

Se connecter avec `admin@kampusbank.fr` / `Admin1234`.

1. **Clients** : rechercher « martin », puis un bout d'IBAN `7004`. Les critères se combinent.
2. **Comptes** : le PEL de Camille Lefebvre est **bloqué**. Choisir le compte courant de
   Moussa Diallo, cliquer sur **Bloquer**, puis expliquer qu'aucune opération n'y est plus
   possible, ni débit ni crédit (**RG7**). Le débloquer.
3. **Annuler la dernière opération** du compte courant de Lucas (le virement de 20 € de
   Yasmine) : les deux soldes sont restaurés et une ligne « Annulation » apparaît dans
   l'historique des deux comptes (**RG13**).
4. **Verser les intérêts annuels** : confirmer. Quatre comptes sont rémunérés : les Livrets A à
   2,4 % et le PEL de Lucas à 1,75 %. Le PEL bloqué de Camille ne reçoit rien (RG7), et
   les comptes courants non plus. Recliquer : refusé, une seule fois par an.
5. **Statistiques** : 5 clients, 10 comptes, la somme des soldes et le total des dépôts
   effectués. Expliquer pourquoi on affiche les deux (voir le dossier, section 12).

## 4. Le code, si le prof demande (1 min)

| Question probable | Où montrer |
|---|---|
| « Ajouter un type de compte ? » (EC2) | `domaine/compte.py` : `TYPES_COMPTE`, `__init_subclass__`, `calculer_interets` redéfini dans `CompteCourant` |
| « Le solde peut-il devenir négatif ? » (EC3) | `CompteBancaire.debiter` et la propriété `solde` sans setter |
| « Où sont les règles de validation ? » (EC5) | `service/validation.py`, utilisé partout |
| « Passer à MySQL ? » (EC6) | changer `type = "mysql"` dans `kampusbank.toml` ; aucun service ne change |
| « La vue contient-elle du métier ? » (EC8) | `ihm/vues/` n'appelle que les contrôleurs ; test `test_controleurs_n_importent_pas_tkinter` |
| « Le virement est-il atomique ? » (RG11) | `OperationService._executer_virement` et `Depot.enregistrer_operation` |

## Qui présente quoi

- **Zakaria** : comptes, opérations, historique, intérêts (étapes 2 et 3.4).
- **Abdallah** : connexion, sécurité, admin, persistance JSON et MySQL (étapes 1 et 3.1 à 3.3).
- **Oussama** : interface MVC, dossier de conception, statistiques (étape 3.5 et partie 4).

Chacun doit quand même pouvoir expliquer n'importe quelle partie du code (cahier, 8.2).
