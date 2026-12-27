"""Prévient Bing (et les autres moteurs IndexNow) des pages nouvelles ou modifiées.

IndexNow : un message par mise en ligne, avec la liste des adresses. Bing alimente aussi
ChatGPT Search et Copilot. Google ne s'en sert pas : pour lui, le sitemap suffit.
La clé n'a rien de secret : elle est publiée à la racine du site (public/<clé>.txt),
pour prouver que le message vient bien du propriétaire.

Par défaut, envoie les adresses du sitemap en ligne modifiées depuis deux jours
(leur date vient de DATES, src/routes.ts). Lancé par le workflow de mise en ligne, ou à la main :

    python3 outils/indexnow.py                 # pages modifiées depuis 2 jours
    python3 outils/indexnow.py --jours 7
    python3 outils/indexnow.py --url https://extrapass.app/tools/nba-players-birthday/
    python3 outils/indexnow.py --tout          # tout le sitemap
"""

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request

SITE = "https://extrapass.app"
CLE = "c9be0d614a01b7228633593cac3167b6"
POINT = "https://api.indexnow.org/indexnow"
AGENT = {"User-Agent": "extrapass-indexnow"}


def lire(url: str) -> str:
    # Le paramètre contourne le cache : juste après une mise en ligne, l'ancien sitemap peut encore être servi.
    requete = urllib.request.Request(f"{url}?v={int(time.time())}", headers=AGENT)
    with urllib.request.urlopen(requete, timeout=30) as r:
        return r.read().decode("utf-8")


def adresses_du_sitemap(jours: int | None) -> list[str]:
    index = lire(f"{SITE}/sitemap-index.xml")
    urls = []
    limite = dt.date.today() - dt.timedelta(days=jours) if jours is not None else None
    for plan in re.findall(r"<loc>([^<]+)</loc>", index):
        for bloc in re.findall(r"<url>(.*?)</url>", lire(plan), re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", bloc).group(1)
            mod = re.search(r"<lastmod>(\d{4}-\d{2}-\d{2})", bloc)
            if limite is None or (mod and dt.date.fromisoformat(mod.group(1)) >= limite):
                urls.append(loc)
    return urls


def envoyer(urls: list[str]) -> None:
    corps = json.dumps({"host": SITE.removeprefix("https://"), "key": CLE, "keyLocation": f"{SITE}/{CLE}.txt",
                        "urlList": urls}).encode()
    requete = urllib.request.Request(POINT, data=corps, method="POST",
                                     headers={**AGENT, "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(requete, timeout=30) as r:
            print(f"IndexNow : {len(urls)} adresse(s) envoyée(s), réponse {r.status}.")
    except urllib.error.HTTPError as e:
        # 422 : adresses hors du site ; 403 : clé introuvable en ligne ; 429 : trop d'envois.
        print(f"IndexNow : échec HTTP {e.code} : {e.read().decode(errors='replace')[:300]}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jours", type=int, default=2, help="pages modifiées depuis ce nombre de jours (défaut : 2)")
    p.add_argument("--url", action="append", default=[], help="adresse précise, à répéter")
    p.add_argument("--tout", action="store_true", help="tout le sitemap")
    a = p.parse_args()
    urls = a.url or adresses_du_sitemap(None if a.tout else a.jours)
    if not urls:
        print("IndexNow : aucune page modifiée récemment, rien à envoyer.")
        return
    for u in urls:
        print(" ", u)
    envoyer(urls)


if __name__ == "__main__":
    main()
