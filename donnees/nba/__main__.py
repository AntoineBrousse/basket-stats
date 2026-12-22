"""Commandes (depuis le dossier donnees/) :

    uv run python -m nba construire                     # tout, de 1946-47 à 2026-27
    uv run python -m nba construire --saisons 1997,2016 --etapes tirs,actions
    uv run python -m nba maj                            # matchs 2026-27 joués depuis le dernier passage
    uv run python -m nba vues                           # recrée nba.duckdb (vues sur les Parquet)
    uv run python -m nba tests
    uv run python -m nba exemples                       # les questions d'exemple (exemples.sql)
    uv run python -m nba jeu                            # les données des jeux quotidiens (jeu.json, portrait.json)

Relancer ne retélécharge rien : les fichiers GitHub et les réponses NBA.com sont gardés
dans donnees-brutes/. Seule `maj` redemande à NBA.com ce qui change pendant la saison.
"""

import argparse
import sys
import time
from pathlib import Path

from . import cinq, jeu, tests, vues
from .config import DUCKDB, PREMIERE_SAISON, PREMIERE_SAISON_DETAIL, SAISON_EN_COURS, chemin_parquet, saison_txt
from .stockage import connexion
from .tables import actions, boxscores, duels, possessions, referentiels, tirs, tracking

ETAPES = ["boxscores", "referentiels", "tirs", "actions", "cinq", "duels", "possessions", "tracking"]


def _saisons(texte: str | None, debut: int) -> list[int]:
    if not texte:
        return list(range(debut, SAISON_EN_COURS + 1))
    annees = []
    for morceau in texte.split(","):
        if "-" in morceau:
            a, b = morceau.split("-")
            annees += range(int(a), int(b) + 1)
        else:
            annees.append(int(morceau))
    return [a for a in annees if a >= debut]


def construire(saisons: str | None, etapes: list[str], rafraichir: bool = False):
    t0 = time.time()
    inconnues = set(etapes) - set(ETAPES)
    if inconnues:
        sys.exit(f"étapes inconnues : {', '.join(inconnues)} (possibles : {', '.join(ETAPES)})")

    def boucle(etape, debut, fonction):
        if etape not in etapes:
            return
        print(f"== {etape}")
        for annee in _saisons(saisons, debut):
            print(f"  {saison_txt(annee)} : {fonction(annee)}", flush=True)

    boucle("boxscores", PREMIERE_SAISON, lambda a: boxscores.construire(a, rafraichir))
    if "referentiels" in etapes:
        print("== referentiels")
        print(" ", referentiels.construire(rafraichir))
    boucle("tirs", PREMIERE_SAISON_DETAIL, lambda a: tirs.construire(a, rafraichir))
    boucle("actions", PREMIERE_SAISON_DETAIL, lambda a: actions.construire(a, rafraichir))
    boucle("cinq", PREMIERE_SAISON_DETAIL, cinq.construire)
    boucle("duels", duels.PREMIERE, lambda a: duels.construire(a, rafraichir))
    boucle("possessions", PREMIERE_SAISON_DETAIL, possessions.construire)
    boucle("tracking", tracking.PREMIERE, lambda a: tracking.construire(a, rafraichir))

    absentes = vues.creer()
    if absentes:
        print("vues non créées (tables pas encore construites) :", ", ".join(absentes))
    print(f"terminé en {time.time() - t0:.0f} s")


def bilan() -> str:
    """Où en est la saison en cours. Dernière ligne de `maj`, reprise par la notification de hebdo/maj.sh."""
    n, dernier = connexion().execute(
        f"SELECT count(*), max(date) FROM '{chemin_parquet('matchs', SAISON_EN_COURS)}'"
    ).fetchall()[0]
    return f"{saison_txt(SAISON_EN_COURS)} : {n} matchs, jusqu'au {dernier:%d/%m/%Y}"


def exemples():
    con = connexion(DUCKDB)
    texte = (Path(__file__).parents[1] / "exemples.sql").read_text()
    for bloc in (b.strip() for b in texte.split(";")):
        if "SELECT" not in bloc:
            continue
        titres = [l[3:] for l in bloc.splitlines() if l.startswith("-- ") and l[3:4].isdigit()]
        print("\n" + (titres[0] if titres else ""))
        con.sql(bloc).show(max_rows=15, max_width=200)


def main(argv=None):
    p = argparse.ArgumentParser(prog="nba")
    sous = p.add_subparsers(dest="commande", required=True)
    c = sous.add_parser("construire")
    c.add_argument("--saisons", help="ex. 1997,2016 ou 1996-2025 (défaut : toutes)")
    c.add_argument("--etapes", default=",".join(ETAPES), help=f"parmi {','.join(ETAPES)}")
    sous.add_parser("maj")
    sous.add_parser("vues")
    sous.add_parser("tests")
    sous.add_parser("exemples")
    j = sous.add_parser("jeu")
    j.add_argument("--replanifier", action="store_true", help="refait le calendrier des jeux à partir de demain")
    args = p.parse_args(argv)

    if args.commande == "construire":
        construire(args.saisons, args.etapes.split(","))
    elif args.commande == "maj":
        construire(str(SAISON_EN_COURS), ETAPES, rafraichir=True)
        print(bilan())
    elif args.commande == "vues":
        absentes = vues.creer()
        print("nba.duckdb recréé" + (f" ; absentes : {', '.join(absentes)}" if absentes else ""))
    elif args.commande == "tests":
        sys.exit(0 if tests.lancer() else 1)
    elif args.commande == "exemples":
        exemples()
    elif args.commande == "jeu":
        jeu.construire(args.replanifier)


if __name__ == "__main__":
    main()
