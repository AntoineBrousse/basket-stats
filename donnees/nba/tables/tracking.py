"""Table `tracking_saison` : données de suivi par joueur et par saison (LeagueDashPtStats).

Distance courue, vitesse, pénétrations, touches. Disponible depuis 2013-14.
Unités de la source : miles et miles par heure (les vues ajoutent km et km/h).
"""

import pandas as pd
from nba_api.stats.endpoints import leaguedashptstats

from ..config import SAISON_EN_COURS, saison_txt
from ..sources import nbacom
from ..stockage import connexion, ecrire

PREMIERE = 2013
MESURES = ("SpeedDistance", "Drives", "Possessions")
PHASES = {"Regular Season": "saison", "Playoffs": "playoffs"}


def construire(annee: int, rafraichir: bool = False) -> int:
    if annee < PREMIERE:
        return 0
    morceaux = []
    for type_saison, phase in PHASES.items():
        tables = []
        for mesure in MESURES:
            rep = nbacom.stats(
                leaguedashptstats.LeagueDashPtStats, f"{annee}_{phase}_{mesure}",
                rafraichir=rafraichir and annee == SAISON_EN_COURS,
                season=saison_txt(annee), per_mode_simple="Totals", player_or_team="Player",
                pt_measure_type=mesure, season_type_all_star=type_saison,
            )
            tables.append(nbacom.tableau(rep))
        if not len(tables[0]):
            continue
        df = tables[0]
        for t in tables[1:]:
            df = df.merge(t.drop(columns=["PLAYER_NAME", "TEAM_ID", "TEAM_ABBREVIATION", "GP", "W", "L", "MIN"]),
                          on="PLAYER_ID", how="left")
        df["phase"] = phase
        morceaux.append(df)
    if not morceaux:
        return 0
    con = connexion()
    con.register("t", pd.concat(morceaux, ignore_index=True))
    return ecrire(
        con,
        f"""
        SELECT PLAYER_ID::INTEGER AS joueur_id, '{saison_txt(annee)}' AS saison, phase,
               TEAM_ID::BIGINT AS derniere_equipe_id, GP::INTEGER AS matchs, MIN::DOUBLE AS minutes,
               DIST_MILES AS distance_miles, DIST_MILES_OFF AS distance_miles_attaque,
               DIST_MILES_DEF AS distance_miles_defense,
               AVG_SPEED AS vitesse_mph, AVG_SPEED_OFF AS vitesse_mph_attaque, AVG_SPEED_DEF AS vitesse_mph_defense,
               DRIVES::INTEGER AS penetrations, DRIVE_FGM::INTEGER AS penetrations_tirs_reussis,
               DRIVE_FGA::INTEGER AS penetrations_tirs_tentes, DRIVE_PTS::INTEGER AS penetrations_points,
               DRIVE_PASSES::INTEGER AS penetrations_passes, DRIVE_AST::INTEGER AS penetrations_passes_decisives,
               DRIVE_TOV::INTEGER AS penetrations_pertes,
               TOUCHES::INTEGER AS touches, FRONT_CT_TOUCHES::INTEGER AS touches_demi_terrain,
               TIME_OF_POSS AS minutes_possession, AVG_SEC_PER_TOUCH AS secondes_par_touche,
               AVG_DRIB_PER_TOUCH AS dribbles_par_touche,
               ELBOW_TOUCHES::INTEGER AS touches_coude, POST_TOUCHES::INTEGER AS touches_poste,
               PAINT_TOUCHES::INTEGER AS touches_raquette
        FROM t ORDER BY joueur_id, phase
        """,
        "tracking_saison",
        annee,
    )
