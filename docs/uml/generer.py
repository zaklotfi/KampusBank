"""Régénère les PNG et SVG des diagrammes avec le serveur PlantUML.

Utilisation : python docs/uml/generer.py docs/uml/*.puml
"""

import pathlib
import sys
import urllib.error
import urllib.request
import zlib

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
SERVEUR = "https://www.plantuml.com/plantuml"


def encoder(texte: bytes) -> str:
    """Compresse le texte et l'encode au format attendu par le serveur PlantUML."""
    compresseur = zlib.compressobj(9, zlib.DEFLATED, -15)
    donnees = compresseur.compress(texte) + compresseur.flush()
    resultat = []
    for i in range(0, len(donnees), 3):
        b1, b2, b3 = (donnees[i : i + 3] + b"\0\0")[:3]
        resultat += [
            ALPHABET[b1 >> 2],
            ALPHABET[((b1 & 3) << 4) | (b2 >> 4)],
            ALPHABET[((b2 & 15) << 2) | (b3 >> 6)],
            ALPHABET[b3 & 63],
        ]
    return "".join(resultat)


def generer(fichier: pathlib.Path) -> None:
    """Écrit fichier.png et fichier.svg à côté du fichier .puml."""
    code = encoder(fichier.read_bytes())
    for format_image in ("png", "svg"):
        requete = urllib.request.Request(
            f"{SERVEUR}/{format_image}/{code}", headers={"User-Agent": "plantuml-client"}
        )
        try:
            with urllib.request.urlopen(requete, timeout=60) as reponse:
                contenu, statut = reponse.read(), reponse.status
        except urllib.error.HTTPError as erreur:
            # Le serveur renvoie quand même une image avec le message d'erreur.
            contenu, statut = erreur.read(), erreur.code
        fichier.with_suffix(f".{format_image}").write_bytes(contenu)
        print(f"{fichier.stem}.{format_image} : {statut}")


if __name__ == "__main__":
    for chemin in sys.argv[1:]:
        generer(pathlib.Path(chemin))
