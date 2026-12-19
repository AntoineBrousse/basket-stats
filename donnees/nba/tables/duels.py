"""Table `duels` : un attaquant face à un défenseur dans un match (BoxScoreMatchupsV3).

Sources : fichiers `matchups` de GitHub (2017-18 à 2025-26), NBA.com pour la saison en
cours et les matchs absents des fichiers. Les deux viennent du même endpoint : les
fichiers GitHub en sont la version « aplatie », colonnes en snake_case.
"""

import re

import pandas as pd
from nba_api.stats.endpoints import boxscorematchupsv3

from ..config import SAISON_EN_COURS, chemin_parquet, saison_txt
from ..sources import github, nbacom
from ..stockage import connexion, ecrire

PREMIERE = 2017
CHAMPS = [
    "game_id", "team_id", "person_id", "matchups_person_id", "matchup_minutes_sort",
    "partial_possessions", "player_points", "team_points", "matchup_assists", "matchup_turnovers",
    "matchup_blocks", "matchup_field_goals_made", "matchup_field_goals_attempted",
    "matchup_three_pointers_made", "matchup_three_pointers_attempted", "matchup_free_throws_made",
    "matchup_free_throws_attempted", "shooting_fouls", "switches_on", "help_blocks",
    "help_field_goals_made", "help_field_goals_attempted",
]


def _snake(nom: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", nom).lower()


def _nbacom(match_id: str, vide_si_absent: bool) -> pd.DataFrame:
    rep = nbacom.stats(boxscorematchupsv3.BoxScoreMatchupsV3, match_id, vide_si_absent=vide_si_absent,
                       game_id=match_id)
    if rep == nbacom.VIDE:
        return pd.DataFrame(columns=CHAMPS)
    b = rep["boxScoreMatchups"]
    lignes = []
    for cote in ("homeTeam", "awayTeam"):
        equipe = b.get(cote) or {}
        for p in equipe.get("players", []):
            for m in p.get("matchups", []):
                l = {"game_id": match_id, "team_id": equipe["teamId"], "person_id": p["personId"],
                     "matchups_person_id": m["personId"]}
                l.update({_snake(k): v for k, v in m.get("statistics", {}).items()})
                lignes.append(l)
    df = pd.DataFrame(lignes)
    return df.reindex(columns=CHAMPS).astype(str) if len(df) else pd.DataFrame(columns=CHAMPS)


def construire(annee: int, rafraichir: bool = False) -> dict:
    if annee < PREMIERE:
        return {}
    con = connexion()
    con.execute(f"CREATE TABLE b ({', '.join(c + ' VARCHAR' for c in CHAMPS)})").fetchall()
    if annee < SAISON_EN_COURS:
        for po in (False, True):
            with github.csv("matchups", annee, po) as f:
                if f is not None:
                    con.execute(f"INSERT INTO b SELECT {', '.join(CHAMPS)} FROM read_csv('{f}', all_varchar = true)").fetchall()
    con.execute(f"CREATE TABLE m AS SELECT * FROM '{chemin_parquet('matchs', annee)}'").fetchall()
    # Matchs absents des fichiers. Un match de plus de 7 jours sans duels sur NBA.com n'en aura
    # jamais : on le note comme vide pour ne plus le redemander.
    manquants = con.execute(
        """SELECT match_id, date < current_date - 7 FROM m
           WHERE match_id NOT IN (SELECT DISTINCT lpad(game_id, 10, '0') FROM b) ORDER BY 1"""
    ).fetchall()
    if manquants:
        print(f"  {saison_txt(annee)} : {len(manquants)} matchs de duels lus sur NBA.com")
    sans_duels = 0
    for gid, ancien in manquants:
        try:
            df = _nbacom(gid, ancien)  # match terminé : jamais relu
        except Exception as e:
            print(f"    {gid} : pas de duels ({type(e).__name__})")
            continue
        if not len(df):
            sans_duels += 1
        if len(df):
            con.register("df", df)
            con.execute("INSERT INTO b SELECT * FROM df").fetchall()
            con.unregister("df")

    n = ecrire(
        con,
        f"""
        SELECT DISTINCT ON (match_id, attaquant_id, defenseur_id) * FROM (
            SELECT lpad(b.game_id, 10, '0') AS match_id, '{saison_txt(annee)}' AS saison, m.phase,
                b.person_id::INTEGER AS attaquant_id, b.team_id::BIGINT AS equipe_attaque_id,
                b.matchups_person_id::INTEGER AS defenseur_id,
                CASE WHEN b.team_id::BIGINT = m.equipe_dom_id THEN m.equipe_ext_id ELSE m.equipe_dom_id END
                    AS equipe_defense_id,
                b.matchup_minutes_sort::DOUBLE AS secondes,
                b.partial_possessions::DOUBLE AS possessions,
                b.player_points::INTEGER AS points, b.team_points::INTEGER AS points_equipe,
                b.matchup_field_goals_made::INTEGER AS tirs_reussis,
                b.matchup_field_goals_attempted::INTEGER AS tirs_tentes,
                b.matchup_three_pointers_made::INTEGER AS trois_reussis,
                b.matchup_three_pointers_attempted::INTEGER AS trois_tentes,
                b.matchup_free_throws_made::INTEGER AS lf_reussis,
                b.matchup_free_throws_attempted::INTEGER AS lf_tentes,
                b.matchup_assists::INTEGER AS passes, b.matchup_turnovers::INTEGER AS pertes,
                b.matchup_blocks::INTEGER AS contres, b.shooting_fouls::INTEGER AS fautes_tir,
                b.switches_on::INTEGER AS changements_defensifs,
                b.help_blocks::INTEGER AS contres_aide,
                b.help_field_goals_made::INTEGER AS tirs_reussis_aide,
                b.help_field_goals_attempted::INTEGER AS tirs_tentes_aide
            FROM b JOIN m ON m.match_id = lpad(b.game_id, 10, '0')
        )
        ORDER BY match_id, attaquant_id, defenseur_id
        """,
        "duels",
        annee,
    )
    return {"duels": n, "matchs_nbacom": len(manquants), "matchs_sans_duels": sans_duels}
