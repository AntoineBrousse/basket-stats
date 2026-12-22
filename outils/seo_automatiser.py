"""Automatise les rapports Search Console et Bing à partir du sitemap publié."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sortie",
        default="rapports-seo",
        help="Dossier local de sortie (par défaut : rapports-seo/).",
    )
    parser.add_argument(
        "--submit-bing",
        action="store_true",
        help="Soumet explicitement toutes les URL du sitemap à Bing.",
    )
    return parser.parse_args()


def lancer(commande):
    print(f"\n$ {' '.join(commande)}")
    resultat = subprocess.run(commande, cwd=RACINE)
    if resultat.returncode != 0:
        raise RuntimeError(f"Commande échouée ({resultat.returncode})")


def main():
    args = arguments()
    sortie = (RACINE / args.sortie).resolve()
    sortie.mkdir(parents=True, exist_ok=True)

    google = sortie / "google-search-console.json"
    google_csv = sortie / "google-search-console.csv"
    google_performances = sortie / "google-performances.json"
    lancer(
        [
            str(RACINE / ".venv/bin/python"),
            str(RACINE / "outils/search_console.py"),
            "--all-sitemap",
            "--export-json",
            str(google),
            "--export-csv",
            str(google_csv),
            "--export-performances",
            str(google_performances),
        ]
    )

    bing = sortie / "bing-webmaster.json"
    bing_csv = sortie / "bing-webmaster.csv"
    commande = [
        sys.executable,
        str(RACINE / "outils/bing_webmaster.py"),
        "--all-sitemap",
        "--export-json",
        str(bing),
        "--export-csv",
        str(bing_csv),
    ]
    if args.submit_bing:
        commande.append("--submit-bing")
    lancer(commande)

    print(
        json.dumps(
            {
                "sortie": str(sortie),
                "google": [str(google), str(google_csv), str(google_performances)],
                "bing": [str(bing), str(bing_csv)],
                "soumissionBing": args.submit_bing,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
