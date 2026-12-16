"""Génère data/demo.json : 1 admin, 5 clients, 10 comptes, 30 transactions (A8).

Usage : python outils/generer_demo.py [fichier]

Les soldes sont calculés à partir des transactions, en respectant les règles :
dépôt >= 1 € (RG8), retrait entre 1 € et 1 000 € (RG9), solde jamais négatif (EC3),
virement = VIREMENT_EMIS + VIREMENT_RECU (RG10, RG11).
Mots de passe : Admin1234 pour l'admin, Demo1234 pour les clients (hachés, RG1).
"""

from __future__ import annotations

import random
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from kampusbank.domaine import (
    CompteBancaire,
    StatutCompte,
    Transaction,
    TypeTransaction,
    User,
    creer_compte,
)
from kampusbank.persistance import DepotJson
from kampusbank.service.securite import hacher_mot_de_passe

RACINE = Path(__file__).resolve().parent.parent
DEBUT = datetime(2026, 11, 2, 9, 0)

CLIENTS = [
    ("Benali", "Yasmine", "yasmine.benali@exemple.fr", "0611223344", "12 rue Victor Hugo, 69003 Lyon",
     date(2003, 4, 12)),
    ("Martin", "Lucas", "lucas.martin@exemple.fr", "0622334455", "5 avenue Jean Jaurès, 31000 Toulouse",
     date(2002, 9, 30)),
    ("Nguyen", "Linh", "linh.nguyen@exemple.fr", "0633445566", "8 place Bellecour, 69002 Lyon",
     date(2004, 1, 8)),
    ("Diallo", "Moussa", "moussa.diallo@exemple.fr", "0644556677", "27 rue de la Paix, 44000 Nantes",
     date(2001, 6, 21)),
    ("Lefebvre", "Camille", "camille.lefebvre@exemple.fr", "0655667788",
     "3 boulevard Gambetta, 59000 Lille", date(2003, 11, 2)),
]
# (index du client, type de compte) : 10 comptes
COMPTES = [(0, "COURANT"), (0, "LIVRET_A"), (1, "COURANT"), (1, "PEL"), (2, "COURANT"),
           (2, "LIVRET_A"), (3, "COURANT"), (4, "COURANT"), (4, "LIVRET_A"), (4, "PEL")]


def iban(numero: int) -> str:
    chiffres = f"{numero:019d}"
    return "FR76-KPBK-" + "-".join(chiffres[i:i + 4] for i in range(0, 16, 4)) + "-" + chiffres[16:]


def generer(fichier: Path) -> None:
    hasard = random.Random(2026)
    if fichier.exists():
        fichier.unlink()
    depot = DepotJson(fichier)

    admin = User(1, "Admin", "KampusBank", "admin@kampusbank.fr", "0100000000",
                 "1 rue de la Banque, 75000 Paris", date(1990, 1, 1),
                 hacher_mot_de_passe("Admin1234"), admin=True)
    users = [admin]
    hash_client = hacher_mot_de_passe("Demo1234")
    for i, (nom, prenom, email, tel, adresse, naissance) in enumerate(CLIENTS, start=2):
        users.append(User(i, nom, prenom, email, tel, adresse, naissance, hash_client))

    soldes: dict[int, Decimal] = {}
    comptes_info: list[tuple[int, int, str]] = []
    for numero, (index_client, type_code) in enumerate(COMPTES, start=1):
        comptes_info.append((numero, users[index_client + 1].id, type_code))
        soldes[numero] = Decimal("0.00")

    transactions: list[Transaction] = []
    moment = DEBUT

    def ajouter(type_: TypeTransaction, montant: Decimal, source: int | None,
                destinataire: int | None, libelle: str) -> None:
        transactions.append(Transaction(len(transactions) + 1, source, destinataire, type_,
                                        montant, moment, libelle))

    def avancer() -> None:
        nonlocal moment
        moment += timedelta(hours=hasard.randint(5, 30), minutes=hasard.randint(0, 59))

    def montant(mini: int, maxi: int) -> Decimal:
        return Decimal(hasard.randint(mini * 100, maxi * 100)) / 100

    # 10 dépôts d'ouverture
    for numero, _, _ in comptes_info:
        m = montant(150, 1500)
        soldes[numero] += m
        ajouter(TypeTransaction.DEPOT, m, None, numero, "Dépôt d'ouverture")
        avancer()

    # 20 transactions de plus : 6 retraits, 4 virements (8), 6 dépôts, mélangés
    etapes = ["RETRAIT"] * 6 + ["VIREMENT"] * 4 + ["DEPOT"] * 6
    hasard.shuffle(etapes)
    libelles_depot = ["Salaire job étudiant", "Bourse", "Remboursement", "Virement des parents"]
    libelles_retrait = ["Retrait DAB", "Courses", "Sortie cinéma", "Livres"]
    for etape in etapes:
        if etape == "DEPOT":
            numero = hasard.choice(comptes_info)[0]
            m = montant(20, 600)
            soldes[numero] += m
            ajouter(TypeTransaction.DEPOT, m, None, numero, hasard.choice(libelles_depot))
        elif etape == "RETRAIT":
            numero = hasard.choice([n for n, _, _ in comptes_info if soldes[n] >= 10])
            m = montant(1, int(min(soldes[numero], Decimal(1000)) // 2))
            soldes[numero] -= m
            ajouter(TypeTransaction.RETRAIT, m, numero, None, hasard.choice(libelles_retrait))
        else:
            source, destinataire = hasard.sample([n for n, _, _ in comptes_info], 2)
            m = montant(5, int(soldes[source] // 3))
            soldes[source] -= m
            soldes[destinataire] += m
            ajouter(TypeTransaction.VIREMENT_EMIS, m, source, destinataire, "Virement")
            ajouter(TypeTransaction.VIREMENT_RECU, m, source, destinataire, "Virement")
        avancer()

    comptes: list[CompteBancaire] = [
        creer_compte(type_code, numero, proprietaire, iban(7_000_000 + numero * 1_337),
                     DEBUT - timedelta(days=30 - numero), soldes[numero],
                     StatutCompte.BLOQUE if numero == 10 else StatutCompte.ACTIF)
        for numero, proprietaire, type_code in comptes_info
    ]

    for user in users:
        depot.sauver_user(user)
    depot.enregistrer_operation(comptes, transactions)
    print(f"{fichier} : {len(users)} utilisateurs, {len(comptes)} comptes, "
          f"{len(transactions)} transactions")


if __name__ == "__main__":
    generer(Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "data" / "demo.json")
