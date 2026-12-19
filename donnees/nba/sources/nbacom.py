"""Client NBA.com : pauses entre les appels, reprises, réponses gardées en cache.

À lancer depuis le PC : NBA.com bloque souvent les serveurs cloud.
Chaque réponse est écrite dans donnees-brutes/nbacom/<endpoint>/<cle>.json et n'est
jamais redemandée, sauf avec rafraichir=True (saison en cours).
"""

import json
import time
from pathlib import Path

import pandas as pd
import requests

from ..config import BRUT

DOSSIER = BRUT / "nbacom"
PAUSE = 0.8  # secondes minimum entre deux appels
_dernier = 0.0


def _attendre():
    global _dernier
    reste = PAUSE - (time.time() - _dernier)
    if reste > 0:
        time.sleep(reste)
    _dernier = time.time()


def _avec_reprises(fonction, quoi: str):
    for essai in range(6):
        _attendre()
        try:
            return fonction()
        except (requests.RequestException, ValueError) as e:  # délais, 429, 5xx, JSON tronqué
            code = getattr(getattr(e, "response", None), "status_code", None)
            if essai == 5 or (code is not None and 400 <= code < 500 and code != 429):
                raise
            attente = [5, 15, 30, 60, 120][essai]
            print(f"  {quoi} : {type(e).__name__}, nouvel essai dans {attente} s")
            time.sleep(attente)


def _cache(endpoint: str, cle: str) -> Path:
    return DOSSIER / endpoint / f"{cle}.json"


def _lire_ou_appeler(fichier: Path, appel, quoi: str, rafraichir: bool) -> dict:
    if fichier.exists() and not rafraichir:
        return json.loads(fichier.read_text())
    donnees = _avec_reprises(appel, quoi)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    tmp = fichier.with_suffix(".tmp")
    tmp.write_text(json.dumps(donnees))
    tmp.rename(fichier)
    return donnees


VIDE = {"vide": True}


def stats(endpoint_cls, cle: str, rafraichir: bool = False, vide_si_absent: bool = False, **params) -> dict:
    """Appel d'un endpoint nba_api (stats.nba.com), réponse JSON brute.

    vide_si_absent : si NBA.com n'a pas de données (réponse vide que nba_api n'arrive pas à
    lire), on garde en cache une réponse {"vide": true} pour ne pas redemander."""
    nom = endpoint_cls.__name__
    fichier = _cache(nom, cle)
    try:
        return _lire_ou_appeler(
            fichier, lambda: endpoint_cls(**params, timeout=90).get_dict(), f"{nom} {cle}", rafraichir
        )
    except (IndexError, KeyError):
        if not vide_si_absent:
            raise
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(json.dumps(VIDE))
        return VIDE


def en_cache(endpoint_cls, cle: str) -> bool:
    return _cache(endpoint_cls.__name__, cle).exists()


def tableau(reponse: dict, nom: str | None = None, indice: int = 0) -> pd.DataFrame:
    """Un resultSet de la réponse en DataFrame (formats V2 'resultSets' et 'resultSet')."""
    sets = reponse.get("resultSets", reponse.get("resultSet"))
    if isinstance(sets, dict):
        sets = [sets]
    rs = next(s for s in sets if s["name"] == nom) if nom else sets[indice]
    return pd.DataFrame(rs["rowSet"], columns=rs["headers"])
