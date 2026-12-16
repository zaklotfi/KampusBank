-- Schéma MySQL de KampusBank (option du cahier des charges).
-- Usage : mysql -u root -p < kampusbank/persistance/sql/schema.sql
-- Montants en DECIMAL(12,2) : jamais de FLOAT pour de l'argent.

CREATE DATABASE IF NOT EXISTS kampusbank CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kampusbank;

CREATE TABLE IF NOT EXISTS utilisateur (
    id                INT          NOT NULL PRIMARY KEY,
    nom               VARCHAR(100) NOT NULL,
    prenom            VARCHAR(100) NOT NULL,
    email             VARCHAR(255) NOT NULL,
    telephone         CHAR(10)     NOT NULL,
    adresse           VARCHAR(255) NOT NULL,
    date_naissance    DATE         NOT NULL,
    mot_de_passe_hash VARCHAR(100) NOT NULL,              -- RG1 : hash bcrypt
    admin             BOOLEAN      NOT NULL DEFAULT FALSE,
    echecs_connexion  INT          NOT NULL DEFAULT 0,    -- RG3
    bloque_jusqu_a    DATETIME     NULL,                  -- RG3
    CONSTRAINT uq_utilisateur_email UNIQUE (email)        -- RG14
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS compte (
    id              INT           NOT NULL PRIMARY KEY,
    type            VARCHAR(30)   NOT NULL,               -- code du registre TYPES_COMPTE (EC2)
    proprietaire_id INT           NOT NULL,
    iban            CHAR(33)      NOT NULL,
    date_creation   DATETIME      NOT NULL,
    solde           DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    statut          ENUM('ACTIF', 'BLOQUE') NOT NULL DEFAULT 'ACTIF',
    CONSTRAINT uq_compte_iban UNIQUE (iban),              -- RG4
    CONSTRAINT ck_compte_solde CHECK (solde >= 0),        -- EC3
    CONSTRAINT fk_compte_proprietaire FOREIGN KEY (proprietaire_id)
        REFERENCES utilisateur (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- Pas de clé étrangère vers compte : l'historique reste lisible
-- même après la suppression d'un compte.
CREATE TABLE IF NOT EXISTS transaction_bancaire (
    id                     INT           NOT NULL PRIMARY KEY,
    compte_source_id       INT           NULL,
    compte_destinataire_id INT           NULL,
    type ENUM('DEPOT', 'RETRAIT', 'VIREMENT_EMIS', 'VIREMENT_RECU', 'ANNULATION', 'INTERETS') NOT NULL,
    montant                DECIMAL(12,2) NOT NULL,
    date                   DATETIME(6)   NOT NULL,
    libelle                VARCHAR(255)  NOT NULL DEFAULT '',
    CONSTRAINT ck_transaction_montant CHECK (montant > 0),
    INDEX ix_transaction_source (compte_source_id),
    INDEX ix_transaction_destinataire (compte_destinataire_id)
) ENGINE = InnoDB;
