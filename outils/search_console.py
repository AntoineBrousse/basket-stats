# /// script
# dependencies = [
#   "google-api-python-client",
#   "google-auth-oauthlib",
# ]
# ///
"""Inspecte l'état d'indexation des URL via l'API Google Search Console."""

import argparse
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


def authentifier():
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
        Credentials.from_authorized_user_file(JETON, SCOPES)
        if JETON.is_file()
        else None
    )
    if identifiants and identifiants.expired and identifiants.refresh_token:
        identifiants.refresh(Request())

    if not identifiants or not identifiants.valid:
        flux = InstalledAppFlow.from_client_secrets_file(IDENTIFIANTS, SCOPES)
        identifiants = flux.run_local_server(port=0)

    JETON.write_text(identifiants.to_json())
    os.chmod(JETON, 0o600)
    return identifiants


def main():
    args = arguments()
    from googleapiclient.discovery import build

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


if __name__ == "__main__":
    main()
