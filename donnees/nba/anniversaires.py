"""Prépare les données de « Quel joueur NBA est né le même jour que toi ? » (src/data/anniversaires.json).

Une ligne par joueur ayant joué au moins un match de saison régulière, avec une date de naissance
connue : identifiant, nom, date de naissance, points et matchs en carrière (saison régulière),
première et dernière saison. Triés par points marqués, du plus haut au plus bas : la page affiche
les joueurs dans cet ordre. S'y ajoutent les stars actuelles : les meilleurs marqueurs en carrière encore en activité,
et les meilleurs marqueurs par match de la dernière saison complète.

Depuis le dossier donnees/ :

    uv run python -m nba.anniversaires
"""

import json

import duckdb

from . import config

SORTIE = config.RACINE / "src/data/anniversaires.json"
DERNIERE = config.SAISON_EN_COURS - 1  # dernière saison complète, pour classer les stars actuelles
VETERANS = 6  # meilleurs marqueurs en carrière encore en activité
VEDETTES = 14  # meilleurs marqueurs par match de la dernière saison complète
MIN_MATCHS = 40


def construire() -> None:
    c = duckdb.connect()
    c.execute(f"""CREATE TABLE s AS
        SELECT joueur_id, left(saison, 4)::INT an, count(*) matchs, sum(points) points
        FROM read_parquet('{config.PARQUET}/stats_match/*.parquet', union_by_name = true) WHERE phase = 'saison' GROUP BY ALL""")
    dernier = c.execute(f"SELECT max(date)::DATE::VARCHAR FROM read_parquet('{config.PARQUET}/stats_match/{config.SAISON_EN_COURS}.parquet') WHERE phase = 'saison'").fetchone()[0]
    c.execute(f"""CREATE TABLE t AS
        SELECT joueur_id, nom, date_naissance::VARCHAR ne, sum(points)::INT points, sum(matchs)::INT matchs, min(an) de, max(an) a
        FROM s JOIN read_parquet('{config.PARQUET}/joueurs.parquet') USING (joueur_id) GROUP BY ALL""")
    total, sans = c.execute("SELECT count(*), count(*) FILTER (ne IS NULL) FROM t").fetchone()
    joueurs = c.execute("SELECT joueur_id, nom, ne, points, matchs, de, a FROM t WHERE ne IS NOT NULL ORDER BY points DESC, nom").fetchall()
    actifs = sum(1 for j in joueurs if j[6] == config.SAISON_EN_COURS)
    # Les stars actuelles : les meilleurs marqueurs en carrière encore en activité, puis ceux qui ont marqué
    # le plus de points par match lors de la dernière saison complète. Classées par points en carrière.
    vedettes = [x[0] for x in c.execute("""
        WITH carriere AS (SELECT joueur_id FROM t WHERE a = ? AND ne IS NOT NULL ORDER BY points DESC LIMIT ?),
             saison AS (SELECT joueur_id FROM s JOIN t USING (joueur_id) WHERE s.an = ? AND t.a = ? AND t.ne IS NOT NULL
                        AND s.matchs >= ? ORDER BY s.points / s.matchs DESC LIMIT ?)
        SELECT joueur_id FROM (SELECT * FROM carriere UNION SELECT * FROM saison) JOIN t USING (joueur_id) ORDER BY t.points DESC""",
        [config.SAISON_EN_COURS, VETERANS, DERNIERE, config.SAISON_EN_COURS, MIN_MATCHS, VEDETTES]).fetchall()]

    SORTIE.write_text(json.dumps({
        "source": "Base NBA locale (box scores et référentiels NBA.com), saisons régulières.",
        "saison_en_cours": config.SAISON_EN_COURS, "date": dernier,
        "joueurs_total": total, "sans_date": sans, "actifs": actifs,
        "derniere_saison": DERNIERE, "min_matchs": MIN_MATCHS, "vedettes": vedettes,
        "colonnes": ["id", "nom", "naissance", "points", "matchs", "premiere", "derniere"],
        "joueurs": [list(j) for j in joueurs],
    }, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{SORTIE.relative_to(config.RACINE)} : {len(joueurs)} joueurs ({sans} sans date, {actifs} en activité), {SORTIE.stat().st_size / 1000:.0f} Ko")


if __name__ == "__main__":
    construire()
