"""Prépare les données de « Quel joueur NBA fait ta taille ? » (src/data/tailles.json).

Une entrée par taille officielle (au pouce près) : combien de joueurs depuis 1946, les trois
meilleurs marqueurs de l'histoire, le meilleur marqueur de la dernière saison complète et les
joueurs de la saison en cours. S'y ajoute la taille moyenne de la ligue par saison.

Tout est compté en saison régulière. NBA.com ne garde qu'une taille par joueur : la dernière connue.

Depuis le dossier donnees/ :

    uv run python -m nba.tailles
"""

import json

import duckdb

from . import config

SORTIE = config.RACINE / "src/data/tailles.json"
DERNIERE = config.SAISON_EN_COURS - 1  # dernière saison complète
MIN_MATCHS = 20  # pour le meilleur marqueur de la saison
SAISONS_MOYENNE = [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, DERNIERE]


def construire() -> None:
    c = duckdb.connect()
    c.execute(f"""CREATE TABLE j AS
        SELECT joueur_id, nom, poste, taille_cm cm, split_part(taille_pieds, '-', 1)::INT * 12 + split_part(taille_pieds, '-', 2)::INT pouces
        FROM read_parquet('{config.PARQUET}/joueurs.parquet')""")
    c.execute(f"""CREATE TABLE s AS
        SELECT joueur_id, left(saison, 4)::INT an, count(*) matchs, sum(points) points
        FROM read_parquet('{config.PARQUET}/stats_match/*.parquet', union_by_name = true) WHERE phase = 'saison' GROUP BY ALL""")
    dernier = c.execute(f"SELECT max(date)::DATE::VARCHAR FROM read_parquet('{config.PARQUET}/stats_match/{config.SAISON_EN_COURS}.parquet') WHERE phase = 'saison'").fetchone()[0]

    # Joueurs ayant joué au moins un match de saison régulière.
    c.execute("CREATE TABLE p AS SELECT joueur_id, sum(points)::INT points, min(an) de, max(an) a FROM s GROUP BY 1")
    c.execute("CREATE TABLE t AS SELECT * FROM p JOIN j USING (joueur_id)")
    total, sans = c.execute("SELECT count(*), count(*) FILTER (pouces IS NULL) FROM t").fetchone()

    tailles = []
    for pouces, cm, n in c.execute("SELECT pouces, any_value(cm), count(*) FROM t WHERE pouces IS NOT NULL GROUP BY 1 ORDER BY 1").fetchall():
        histoire = c.execute("SELECT joueur_id, nom, points, de, a FROM t WHERE pouces = ? ORDER BY points DESC, nom LIMIT 3", [pouces]).fetchall()
        meilleur = c.execute("""SELECT joueur_id, nom, round(s.points / matchs, 1) FROM s JOIN j USING (joueur_id)
            WHERE an = ? AND pouces = ? AND matchs >= ? ORDER BY s.points / matchs DESC LIMIT 1""", [DERNIERE, pouces, MIN_MATCHS]).fetchone()
        derniere = c.execute("SELECT count(*) FROM s JOIN j USING (joueur_id) WHERE an = ? AND pouces = ?", [DERNIERE, pouces]).fetchone()[0]
        actuels = [x[0] for x in c.execute("SELECT nom FROM s JOIN j USING (joueur_id) WHERE an = ? AND pouces = ? ORDER BY s.points DESC, nom",
                                           [config.SAISON_EN_COURS, pouces]).fetchall()]
        tailles.append({
            "pouces": pouces, "cm": cm, "total": n, "derniere": derniere,
            "histoire": [{"id": i, "nom": nom, "points": pts, "de": de, "a": a} for i, nom, pts, de, a in histoire],
            "meilleur": meilleur and {"id": meilleur[0], "nom": meilleur[1], "points": meilleur[2]},
            "actuels": actuels,
        })

    # Moyenne simple : chaque joueur de la saison compte une fois. Poste = le premier donné par NBA.com.
    moyennes = [dict(zip(("an", "cm", "arrieres", "ailiers", "pivots"), x)) for x in c.execute(f"""
        SELECT an, round(avg(cm), 1), round(avg(cm) FILTER (poste LIKE 'G%'), 1), round(avg(cm) FILTER (poste LIKE 'F%'), 1), round(avg(cm) FILTER (poste LIKE 'C%'), 1)
        FROM s JOIN j USING (joueur_id) WHERE an IN ({", ".join(map(str, SAISONS_MOYENNE))}) GROUP BY 1 ORDER BY 1""").fetchall()]

    SORTIE.write_text(json.dumps({
        "source": "Base NBA locale (box scores et référentiels NBA.com), saisons régulières.",
        "derniere_saison": DERNIERE, "saison_en_cours": config.SAISON_EN_COURS, "date": dernier, "min_matchs": MIN_MATCHS,
        "joueurs": total - sans, "sans_taille": sans, "tailles": tailles, "moyennes": moyennes,
    }, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{SORTIE.relative_to(config.RACINE)} : {len(tailles)} tailles, {total - sans} joueurs, {SORTIE.stat().st_size / 1000:.0f} Ko")


if __name__ == "__main__":
    construire()
