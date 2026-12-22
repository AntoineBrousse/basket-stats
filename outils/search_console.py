# /// script
# dependencies = [
#   "google-api-python-client",
#   "google-auth-oauthlib",
# ]
# ///
"""Lit Google Search Console : indexation des URL, recherches, et affichages dans les réponses IA de Google.

Avec --envoyer-sitemap, renvoie aussi le sitemap (une autorisation Google à part, demandée la première fois).
Google n'offre pas d'API pour « Demander une indexation » : ça se fait à la main dans Search Console.
"""

import argparse
import datetime
import json
import os
import csv
import re
import urllib.request
import urllib.parse
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / ".search-console"
IDENTIFIANTS = DOSSIER / "client_secret.json"
JETON = DOSSIER / "token.json"
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
# Droit d'écriture gardé à part : les rapports n'utilisent que le jeton en lecture seule.
JETON_ECRITURE = DOSSIER / "token-ecriture.json"
SCOPES_ECRITURE = ["https://www.googleapis.com/auth/webmasters"]
SITEMAP = "https://extrapass.app/sitemap-index.xml"
URLS = [
    "https://extrapass.app/fr/analyses/",
    "https://extrapass.app/fr/",
    "https://extrapass.app/fr/glossaire/",
    "https://extrapass.app/glossary/true-shooting/",
    "https://extrapass.app/fr/mentions-legales/",
    "https://extrapass.app/fr/analyses/tir-mi-distance/",
    "https://extrapass.app/fr/glossaire/true-shooting/",
]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site-url",
        default="sc-domain:extrapass.app",
        help="Propriété Search Console, par défaut sc-domain:extrapass.app.",
    )
    parser.add_argument(
        "urls",
        nargs="*",
        default=URLS,
        help="URL à inspecter. Par défaut, les 7 URL du rapport.",
    )
    parser.add_argument(
        "--all-sitemap",
        action="store_true",
        help="Inspecte toutes les URL canonicals du sitemap-0.xml.",
    )
    parser.add_argument(
        "--envoyer-sitemap",
        action="store_true",
        help="Renvoie seulement le sitemap à Google (ouvre le navigateur la première fois).",
    )
    parser.add_argument(
        "--jours",
        type=int,
        default=28,
        help="Période des recherches et des affichages IA (28 jours par défaut).",
    )
    parser.add_argument(
        "--export-performances",
        help="Enregistre les recherches et les affichages IA (JSON) dans ce chemin.",
    )
    parser.add_argument(
        "--export-json",
        help="Enregistre le rapport JSON dans ce chemin.",
    )
    parser.add_argument(
        "--export-csv",
        help="Enregistre le rapport CSV dans ce chemin.",
    )
    return parser.parse_args()


def urls_du_sitemap():
    url = "https://extrapass.app/sitemap-0.xml"
    requete = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ExtraPass-SEO-Automation/1.0",
            "Accept": "application/xml,text/xml,*/*",
        },
    )
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        xml = reponse.read().decode("utf-8")
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def exporter(resultats, chemin_json=None, chemin_csv=None):
    if chemin_json:
        cible = Path(chemin_json)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(json.dumps(resultats, ensure_ascii=False, indent=2))
    if chemin_csv:
        cible = Path(chemin_csv)
        cible.parent.mkdir(parents=True, exist_ok=True)
        colonnes = list(resultats[0]) if resultats else []
        with cible.open("w", newline="", encoding="utf-8") as fichier:
            writer = csv.DictWriter(fichier, fieldnames=colonnes)
            writer.writeheader()
            writer.writerows(resultats)


def authentifier(jeton=JETON, scopes=SCOPES):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    DOSSIER.mkdir(mode=0o700, exist_ok=True)
    os.chmod(DOSSIER, 0o700)
    if not IDENTIFIANTS.is_file():
        raise FileNotFoundError(
            f"Fichier OAuth absent : {IDENTIFIANTS}\n"
            "Télécharge les identifiants OAuth de type « Application de bureau » "
            "et place-les à cet emplacement."
        )
    os.chmod(IDENTIFIANTS, 0o600)

    identifiants = (
        Credentials.from_authorized_user_file(jeton, scopes)
        if jeton.is_file()
        else None
    )
    if identifiants and identifiants.expired and identifiants.refresh_token:
        identifiants.refresh(Request())

    if not identifiants or not identifiants.valid:
        flux = InstalledAppFlow.from_client_secrets_file(IDENTIFIANTS, scopes)
        identifiants = flux.run_local_server(port=0)

    jeton.write_text(identifiants.to_json())
    os.chmod(jeton, 0o600)
    return identifiants


def performances(service, site_url, jours):
    """Clics et impressions : recherche classique, puis réponses IA (AI Overviews, AI Mode, Discover)."""
    fin = datetime.date.today()
    periode = {"startDate": str(fin - datetime.timedelta(days=jours)), "endDate": str(fin)}

    def lire(**corps):
        reponse = service.searchanalytics().query(siteUrl=site_url, body={**periode, **corps}).execute()
        return reponse.get("rows", [])

    # Google ne donne ni les requêtes ni la position pour les réponses IA.
    ia = {
        type_: {"total": lire(type=type_, scope="generativeAi"),
                "pages": lire(type=type_, scope="generativeAi", dimensions=["page"], rowLimit=1000)}
        for type_ in ("web", "discover")
    }
    recherche = {"total": lire(dataState="all")}
    for nom, dimension in (("pages", "page"), ("requetes", "query"), ("jours", "date")):
        recherche[nom] = lire(dataState="all", dimensions=[dimension], rowLimit=1000)
    return {"periode": periode, "recherche": recherche, "ia": ia}


def resume(rapport):
    def total(lignes):
        ligne = lignes[0] if lignes else {}
        return f"{ligne.get('impressions', 0):.0f} impressions, {ligne.get('clicks', 0):.0f} clics"

    print(f"\nDu {rapport['periode']['startDate']} au {rapport['periode']['endDate']}")
    print(f"  Recherche Google      : {total(rapport['recherche']['total'])}")
    print(f"  Réponses IA de Google : {total(rapport['ia']['web']['total'])}")
    print(f"  IA dans Discover      : {total(rapport['ia']['discover']['total'])}")
    for ligne in sorted(rapport["recherche"]["requetes"], key=lambda r: -r["impressions"])[:10]:
        print(f"  {ligne['impressions']:>4.0f} imp.  position {ligne['position']:>4.1f}  {ligne['keys'][0]}")


def main():
    args = arguments()
    from googleapiclient.discovery import build

    if args.envoyer_sitemap:
        service = build(
            "searchconsole", "v1", credentials=authentifier(JETON_ECRITURE, SCOPES_ECRITURE), cache_discovery=False
        )
        service.sitemaps().submit(siteUrl=args.site_url, feedpath=SITEMAP).execute()
        etat = service.sitemaps().get(siteUrl=args.site_url, feedpath=SITEMAP).execute()
        print(f"Sitemap renvoyé à Google : {etat.get('lastSubmitted')}")
        return

    service = build("searchconsole", "v1", credentials=authentifier(), cache_discovery=False)
    urls = urls_du_sitemap() if args.all_sitemap else args.urls
    resultats = []
    for url in urls:
        resultat = (
            service.urlInspection()
            .index()
            .inspect(body={"inspectionUrl": url, "siteUrl": args.site_url})
            .execute()
        )
        indexation = resultat.get("inspectionResult", {}).get("indexStatusResult", {})
        ligne = {
            "url": url,
            "verdict": indexation.get("verdict"),
            "coverageState": indexation.get("coverageState"),
            "indexingState": indexation.get("indexingState"),
            "lastCrawlTime": indexation.get("lastCrawlTime"),
            "googleCanonical": indexation.get("googleCanonical"),
            "userCanonical": indexation.get("userCanonical"),
            "robotsTxtState": indexation.get("robotsTxtState"),
            "pageFetchState": indexation.get("pageFetchState"),
        }
        resultats.append(ligne)
        print(json.dumps(ligne, ensure_ascii=False))
    exporter(resultats, args.export_json, args.export_csv)

    rapport = performances(service, args.site_url, args.jours)
    resume(rapport)
    if args.export_performances:
        Path(args.export_performances).write_text(json.dumps(rapport, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
