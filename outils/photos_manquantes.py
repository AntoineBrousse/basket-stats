"""Relève les joueurs des jeux que NBA.com n'a pas en photo, dans src/data/sans-photo.json.

Pour eux, le CDN envoie une silhouette grise : l'écran de fin du Portrait montre à la place le dos
de leur maillot. À relancer quand la liste des joueurs change. Compter quelques minutes : une
requête par joueur, sur les en-têtes seulement, sans télécharger d'image.

    python3 outils/photos_manquantes.py
"""

import json
import sys
import time
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
JOUEURS = RACINE / "src/data/portrait.json"
SORTIE = RACINE / "src/data/sans-photo.json"
DOSSIER = "/headshots/nba/latest/520x380/"  # le format affiché par l'écran de fin

connexion = None


def empreinte(fichier: str) -> str | None:
    """L'ETag d'une image, ou None si elle n'existe pas."""
    global connexion
    for essai in range(3):
        try:
            connexion = connexion or HTTPSConnection("cdn.nba.com", timeout=20)
            connexion.request("HEAD", DOSSIER + fichier, headers={"User-Agent": "Python-http.client"})
            reponse = connexion.getresponse()
            reponse.read()
            break
        except (OSError, HTTPException):
            connexion = None
            time.sleep(2 * (essai + 1))
    else:
        sys.exit(f"{fichier} : pas de réponse, rien n'est écrit")
    if reponse.status == 404:
        return None
    if reponse.status != 200:  # un refus n'est pas une photo manquante
        sys.exit(f"{fichier} : réponse {reponse.status}, rien n'est écrit")
    return reponse.getheader("ETag")


def main() -> None:
    joueurs = json.loads(JOUEURS.read_text())["joueurs"]
    silhouette = empreinte("fallback.png")
    sans_photo = [j[0] for j in joueurs if empreinte(f"{j[0]}.png") in (silhouette, None)]
    SORTIE.write_text(json.dumps(sorted(sans_photo), separators=(",", ":")) + "\n")
    print(f"{len(sans_photo)} joueurs sans photo sur {len(joueurs)} -> {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
