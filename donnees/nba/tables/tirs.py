"""Table `tirs` : un tir par ligne, avec sa position.

Sources : fichiers `shotdetail` de GitHub (saison régulière et playoffs, 1996-2025),
ShotChartDetail de NBA.com pour ce que ces fichiers n'ont pas : le play-in, les finales
de Coupe et toute la saison en cours. Les deux ont exactement les mêmes colonnes.
"""

import pandas as pd
from nba_api.stats.endpoints import shotchartdetail

from ..config import SAISON_EN_COURS, chemin_parquet, saison_txt
from ..sources import github, nbacom
from ..stockage import connexion, ecrire

COLONNES = [
    "GAME_ID", "GAME_EVENT_ID", "PLAYER_ID", "TEAM_ID", "PERIOD", "MINUTES_REMAINING",
    "SECONDS_REMAINING", "ACTION_TYPE", "SHOT_TYPE", "SHOT_ZONE_BASIC", "SHOT_ZONE_AREA",
    "SHOT_ZONE_RANGE", "SHOT_DISTANCE", "LOC_X", "LOC_Y", "SHOT_MADE_FLAG", "GAME_DATE",
]


def _nbacom(annee: int, type_saison: str, code: str, rafraichir: bool) -> pd.DataFrame:
    rep = nbacom.stats(
        shotchartdetail.ShotChartDetail,
        f"{annee}_{code}",
        rafraichir=rafraichir,
        team_id=0,
        player_id=0,
        context_measure_simple="FGA",
        season_nullable=saison_txt(annee),
        season_type_all_star=type_saison,
    )
    df = nbacom.tableau(rep, "Shot_Chart_Detail")
    if code == "coupe":
        df = df[df["GAME_ID"].str.startswith("006")]
    return df[COLONNES].astype(str) if len(df) else pd.DataFrame(columns=COLONNES)


ZONE = """CASE SHOT_ZONE_BASIC
    WHEN 'Restricted Area' THEN 'cercle' WHEN 'In The Paint (Non-RA)' THEN 'raquette'
    WHEN 'Mid-Range' THEN 'mi-distance' WHEN 'Left Corner 3' THEN 'corner 3 gauche'
    WHEN 'Right Corner 3' THEN 'corner 3 droit' WHEN 'Above the Break 3' THEN '3 points axe'
    WHEN 'Backcourt' THEN 'terrain adverse' END"""
COTE = """CASE SHOT_ZONE_AREA
    WHEN 'Left Side(L)' THEN 'gauche' WHEN 'Left Side Center(LC)' THEN 'gauche centre'
    WHEN 'Center(C)' THEN 'centre' WHEN 'Right Side Center(RC)' THEN 'droite centre'
    WHEN 'Right Side(R)' THEN 'droite' WHEN 'Back Court(BC)' THEN 'terrain adverse' END"""
TRANCHE = """CASE SHOT_ZONE_RANGE
    WHEN 'Less Than 8 ft.' THEN '0-8' WHEN '8-16 ft.' THEN '8-16' WHEN '16-24 ft.' THEN '16-24'
    WHEN '24+ ft.' THEN '24+' WHEN 'Back Court Shot' THEN 'terrain adverse' END"""


def construire(annee: int, rafraichir: bool = False) -> int:
    con = connexion()
    cols = ", ".join(COLONNES)
    con.execute(f"CREATE TABLE brut ({', '.join(c + ' VARCHAR' for c in COLONNES)})").fetchall()

    if annee < SAISON_EN_COURS:
        for po in (False, True):
            with github.csv("shotdetail", annee, po) as f:
                if f is not None:
                    con.execute(f"INSERT INTO brut SELECT {cols} FROM read_csv('{f}', all_varchar = true)").fetchall()
        types = [("PlayIn", "playin", 2019), ("IST", "coupe", 2023)]
    else:
        types = [("Regular Season", "saison", 0), ("PlayIn", "playin", 0),
                 ("Playoffs", "playoffs", 0), ("IST", "coupe", 0)]
    for type_saison, code, debut in types:
        if annee >= debut:
            df = _nbacom(annee, type_saison, code, rafraichir and annee == SAISON_EN_COURS)
            if len(df):
                con.register("df", df)
                con.execute(f"INSERT INTO brut SELECT {cols} FROM df").fetchall()
                con.unregister("df")

    doublons = con.execute(
        "SELECT count(*) - count(DISTINCT (lpad(GAME_ID, 10, '0'), GAME_EVENT_ID)) FROM brut"
    ).fetchall()[0][0]
    if doublons:
        print(f"  {saison_txt(annee)} : {doublons} tirs en double retirés")

    return ecrire(
        con,
        f"""
        SELECT DISTINCT ON (match_id, num_action)
            lpad(GAME_ID, 10, '0') AS match_id, GAME_EVENT_ID::INTEGER AS num_action,
            PLAYER_ID::INTEGER AS joueur_id, TEAM_ID::BIGINT AS equipe_id,
            '{saison_txt(annee)}' AS saison,
            CASE left(lpad(GAME_ID, 10, '0'), 3) WHEN '002' THEN 'saison' WHEN '004' THEN 'playoffs'
                 WHEN '005' THEN 'play-in' WHEN '006' THEN 'finale coupe' END AS phase,
            strptime(GAME_DATE, '%Y%m%d')::DATE AS date,
            PERIOD::INTEGER AS quart_temps,
            MINUTES_REMAINING::INTEGER * 60 + SECONDS_REMAINING::INTEGER AS secondes_restantes,
            LOC_X::INTEGER AS x, LOC_Y::INTEGER AS y, SHOT_DISTANCE::INTEGER AS distance_pieds,
            {ZONE} AS zone, {COTE} AS cote, {TRANCHE} AS tranche_pieds,
            ACTION_TYPE AS type_tir,
            CASE SHOT_TYPE WHEN '3PT Field Goal' THEN 3 ELSE 2 END AS valeur,
            SHOT_MADE_FLAG = '1' AS reussi
        FROM brut
        -- Un match en train de se jouer n'est pas encore dans `matchs` : ses tirs attendent aussi.
        WHERE lpad(GAME_ID, 10, '0') IN (SELECT match_id FROM '{chemin_parquet('matchs', annee)}')
        ORDER BY match_id, num_action
        """,
        "tirs",
        annee,
    )
