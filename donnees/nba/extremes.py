"""Prépare les données de « Plus grand et plus petit joueur NBA » (src/data/extremes.json).

- les 10 plus grands et les 10 plus petits joueurs de l'histoire ;
- les 5 plus grands et les 5 plus petits de la saison en cours ;
- le plus grand écart de taille entre deux coéquipiers sur le terrain le même soir ;
- les meilleurs marqueurs de l'histoire à 1,75 m ou moins et à 2,18 m ou plus ;
- le nombre de joueurs à 7 pieds (2,13 m) ou plus, et sous 6 pieds (1,83 m), à chaque saison depuis 1980.

Tout est compté en saison régulière. NBA.com ne garde qu'une taille par joueur : la dernière connue.
À égalité de taille, le meilleur marqueur passe devant.

Depuis le dossier donnees/ :

    uv run python -m nba.extremes
"""

import json

import duckdb

from . import config

SORTIE = config.RACINE / "src/data/extremes.json"
LISTE = 10  # joueurs par liste de l'histoire
ACTUELS = 5  # joueurs par liste de la saison en cours
PETIT, GRAND = 69, 86  # seuils des meilleurs marqueurs : 5'9" (1,75 m) et 7'2" (2,18 m)
SEPT_PIEDS, SIX_PIEDS = 84, 72
DEPUIS = 1980


def construire() -> None:
    c = duckdb.connect()
    c.execute(f"""CREATE TABLE j AS
        SELECT joueur_id, nom, taille_cm cm, split_part(taille_pieds, '-', 1)::INT * 12 + split_part(taille_pieds, '-', 2)::INT pouces
        FROM read_parquet('{config.PARQUET}/joueurs.parquet') WHERE coalesce(taille_pieds, '') <> ''""")
    c.execute(f"""CREATE TABLE m AS
        SELECT match_id, joueur_id, equipe_id, left(saison, 4)::INT an, points
        FROM read_parquet('{config.PARQUET}/stats_match/*.parquet', union_by_name = true) WHERE phase = 'saison'""")
    dernier = c.execute("SELECT max(date)::DATE::VARCHAR FROM read_parquet(?) WHERE phase = 'saison'",
                        [f"{config.PARQUET}/stats_match/{config.SAISON_EN_COURS}.parquet"]).fetchone()[0]
    c.execute("""CREATE TABLE t AS SELECT joueur_id, nom, pouces, cm, count(*) matchs, sum(points)::INT points, min(an) de, max(an) a
        FROM m JOIN j USING (joueur_id) GROUP BY ALL""")

    def liste(ordre, limite, condition="TRUE"):
        return [dict(zip(("id", "nom", "pouces", "cm", "de", "a", "matchs", "points"), x)) for x in c.execute(f"""
            SELECT joueur_id, nom, pouces, cm, de, a, matchs, points FROM t WHERE {condition}
            ORDER BY pouces {ordre}, points DESC, nom LIMIT {limite}""").fetchall()]

    # Saison en cours : matchs et points de cette saison seulement.
    def actuels(ordre):
        return [dict(zip(("id", "nom", "pouces", "cm", "matchs", "points"), x)) for x in c.execute(f"""
            SELECT joueur_id, nom, pouces, cm, count(*), sum(points)::INT FROM m JOIN j USING (joueur_id)
            WHERE an = {config.SAISON_EN_COURS} GROUP BY ALL ORDER BY pouces {ordre}, sum(points) DESC, nom LIMIT {ACTUELS}""").fetchall()]

    # Deux coéquipiers inscrits sur la feuille du même match (au moins une minute jouée chacun n'est pas exigé :
    # la feuille de match ne garde que les joueurs entrés en jeu).
    ecart = c.execute("""
        WITH paires AS (
            SELECT g.joueur_id grand, p.joueur_id petit, g.equipe_id, g.an, ja.pouces - jb.pouces ecart
            FROM m g JOIN m p ON g.match_id = p.match_id AND g.equipe_id = p.equipe_id
            JOIN j ja ON ja.joueur_id = g.joueur_id JOIN j jb ON jb.joueur_id = p.joueur_id
            WHERE ja.pouces > jb.pouces)
        SELECT grand, petit, ecart, count(*) matchs, min(an), max(an), equipe_id FROM paires
        WHERE ecart = (SELECT max(ecart) FROM paires) GROUP BY ALL ORDER BY matchs DESC LIMIT 1""").fetchone()
    nom = lambda i: c.execute("SELECT nom, pouces, cm FROM j WHERE joueur_id = ?", [i]).fetchone()

    def meilleurs(condition):
        return [dict(zip(("id", "nom", "pouces", "cm", "points"), x)) for x in c.execute(f"""
            SELECT joueur_id, nom, pouces, cm, points FROM t WHERE {condition} ORDER BY points DESC LIMIT 3""").fetchall()]

    saisons = [dict(zip(("an", "sept_pieds", "sous_six", "joueurs"), x)) for x in c.execute(f"""
        SELECT an, count(DISTINCT joueur_id) FILTER (pouces >= {SEPT_PIEDS}), count(DISTINCT joueur_id) FILTER (pouces < {SIX_PIEDS}),
               count(DISTINCT joueur_id)
        FROM m JOIN j USING (joueur_id) WHERE an >= {DEPUIS} GROUP BY 1 ORDER BY 1""").fetchall()]

    g, p = nom(ecart[0]), nom(ecart[1])
    equipe = c.execute(f"""SELECT nom_complet FROM read_parquet('{config.PARQUET}/equipes.parquet')
        WHERE equipe_id = ? AND ? BETWEEN annee_debut AND annee_fin""", [ecart[6], ecart[4]]).fetchone()[0]
    SORTIE.write_text(json.dumps({
        "source": "Base NBA locale (box scores et référentiels NBA.com), saisons régulières.",
        "saison_en_cours": config.SAISON_EN_COURS, "date": dernier,
        "joueurs": c.execute("SELECT count(*) FROM t").fetchone()[0],
        "grands": liste("DESC", LISTE), "petits": liste("ASC", LISTE),
        "grands_actuels": actuels("DESC"), "petits_actuels": actuels("ASC"),
        "ecart": {"grand": {"id": ecart[0], "nom": g[0], "pouces": g[1], "cm": g[2]},
                  "petit": {"id": ecart[1], "nom": p[0], "pouces": p[1], "cm": p[2]},
                  "pouces": ecart[2], "matchs": ecart[3], "de": ecart[4], "a": ecart[5], "equipe": equipe},
        "seuils": {"petit": PETIT, "grand": GRAND, "sept_pieds": SEPT_PIEDS, "six_pieds": SIX_PIEDS},
        "meilleurs_petits": meilleurs(f"pouces <= {PETIT}"), "meilleurs_grands": meilleurs(f"pouces >= {GRAND}"),
        "saisons": saisons,
    }, ensure_ascii=False, indent=1) + "\n")
    print(f"{SORTIE.relative_to(config.RACINE)} : écart {g[0]} / {p[0]}, {ecart[3]} matchs")


if __name__ == "__main__":
    construire()
