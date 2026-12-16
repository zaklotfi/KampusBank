# Modèle de données MySQL (option du cahier des charges)

Le script de création est [`kampusbank/persistance/sql/schema.sql`](../kampusbank/persistance/sql/schema.sql),
l'implémentation est `kampusbank/persistance/depot_mysql.py` (classe `DepotMySQL`).

## MCD (modèle conceptuel)

```mermaid
erDiagram
    UTILISATEUR ||--o{ COMPTE : "possède (0,n) / appartient à (1,1)"
    COMPTE |o--o{ TRANSACTION : "est source de"
    COMPTE |o--o{ TRANSACTION : "est destinataire de"

    UTILISATEUR {
        int id PK
        string nom
        string prenom
        string email UK "RG14"
        string telephone "RG15"
        string adresse
        date date_naissance
        string mot_de_passe_hash "RG1 bcrypt"
        bool admin "RG2"
        int echecs_connexion "RG3"
        datetime bloque_jusqu_a "RG3"
    }
    COMPTE {
        int id PK
        string type "COURANT, LIVRET_A, PEL... (EC2)"
        string iban UK "RG4"
        datetime date_creation
        decimal solde "jamais négatif (EC3)"
        enum statut "ACTIF ou BLOQUE (RG7)"
    }
    TRANSACTION {
        int id PK
        enum type "DEPOT, RETRAIT, VIREMENT_EMIS, VIREMENT_RECU, ANNULATION, INTERETS"
        decimal montant
        datetime date
        string libelle
    }
```

## MLD (modèle logique)

- **utilisateur** (<u>id</u>, nom, prenom, email *(unique)*, telephone, adresse, date_naissance,
  mot_de_passe_hash, admin, echecs_connexion, bloque_jusqu_a)
- **compte** (<u>id</u>, type, #proprietaire_id → utilisateur.id, iban *(unique)*, date_creation,
  solde, statut)
- **transaction_bancaire** (<u>id</u>, compte_source_id, compte_destinataire_id, type, montant,
  date, libelle)

## Choix

| Choix | Raison |
|---|---|
| `DECIMAL(12,2)` pour l'argent | pas d'erreur d'arrondi comme avec `FLOAT` |
| `CHECK (solde >= 0)` | EC3 vérifié aussi par la base |
| `ON DELETE CASCADE` sur `compte` | supprimer un client supprime ses comptes |
| pas de clé étrangère depuis `transaction_bancaire` | l'historique reste consultable après la suppression d'un compte (comme `DepotJson`) |
| un seul `type` texte au lieu d'une table par sous-classe | ajouter un type de compte (EC2, `LivretJeune`) ne demande aucune modification du schéma |
| `enregistrer_operation` dans une transaction SQL (`COMMIT` / `ROLLBACK`) | RG11 : tout ou rien |

## Lancer les tests sur MySQL

```bash
pip install -e ".[mysql]"
mysql -u root -p < kampusbank/persistance/sql/schema.sql
# remplir [mysql] dans kampusbank.toml, puis :
KAMPUSBANK_MYSQL_TEST=1 pytest tests/test_depot_commun.py
```
