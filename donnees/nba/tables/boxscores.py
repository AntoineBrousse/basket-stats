"""Tables `matchs` et `stats_match` : box scores officiels NBA.com (LeagueGameLog)."""

import pandas as pd
from nba_api.stats.endpoints import boxscoresummaryv3, leaguegamelog

from ..config import SAISON_EN_COURS, saison_txt
from ..sources import nbacom
from ..stockage import connexion, ecrire

# Type de saison NBA.com -> (code du cache, première saison où il existe)
TYPES = {
    "Regular Season": ("saison", 1946),
    "Playoffs": ("playoffs", 1946),
    "PlayIn": ("playin", 2019),
    "IST": ("coupe", 2023),  # on n'en garde que la finale (préfixe 006)
}


def _journal(annee: int, qui: str, rafraichir: bool) -> pd.DataFrame:
    morceaux = []
    for type_saison, (code, debut) in TYPES.items():
        if annee < debut:
            continue
        rep = nbacom.stats(
            leaguegamelog.LeagueGameLog,
            f"{qui}_{annee}_{code}",
            rafraichir=rafraichir and annee == SAISON_EN_COURS,
            season=saison_txt(annee),
            player_or_team_abbreviation=qui,
            season_type_all_star=type_saison,
        )
        df = nbacom.tableau(rep)
        if code == "coupe":
            df = df[df["GAME_ID"].str.startswith("006")]
        if annee == SAISON_EN_COURS:
            # Un match en train de se jouer est listé sans vainqueur, avec un score partiel. On attend
            # sa fin : ses actions, gardées en cache dès la première lecture, resteraient incomplètes.
            df = df[df["WL"].isin(["W", "L"])]
        morceaux.append(df)
    return pd.concat([m for m in morceaux if len(m)], ignore_index=True)


def _domicile_neutre(equipes: pd.DataFrame) -> pd.DataFrame:
    """match_id -> équipe désignée à domicile, pour les matchs où le journal ne le dit pas."""
    nb_dom = equipes.assign(dom=equipes["MATCHUP"].str.contains("vs.", regex=False)).groupby("GAME_ID")["dom"].sum()
    lignes = []
    for gid in nb_dom[nb_dom != 1].index:
        try:
            rep = nbacom.stats(boxscoresummaryv3.BoxScoreSummaryV3, gid, game_id=gid)
            dom = rep["boxScoreSummary"]["homeTeamId"]
        except Exception as e:  # très vieux matchs : pas de résumé
            dom = int(equipes.loc[equipes["GAME_ID"] == gid, "TEAM_ID"].min())
            print(f"  {gid} : domicile inconnu ({type(e).__name__}), choix arbitraire")
        lignes.append({"GAME_ID": gid, "dom_id": int(dom)})
    return pd.DataFrame(lignes, columns=["GAME_ID", "dom_id"]).astype({"GAME_ID": str, "dom_id": "int64"})


PHASE_SQL = """CASE left(GAME_ID, 3) WHEN '002' THEN 'saison' WHEN '004' THEN 'playoffs'
                 WHEN '005' THEN 'play-in' WHEN '006' THEN 'finale coupe' END"""


def construire(annee: int, rafraichir: bool = False) -> dict[str, int]:
    joueurs = _journal(annee, "P", rafraichir)
    equipes = _journal(annee, "T", rafraichir)
    con = connexion()
    con.register("j", joueurs)
    con.register("e", equipes)
    saison = saison_txt(annee)

    n_stats = ecrire(
        con,
        f"""
        SELECT DISTINCT ON (GAME_ID, PLAYER_ID)
            GAME_ID AS match_id, PLAYER_ID::INTEGER AS joueur_id, TEAM_ID::BIGINT AS equipe_id,
            '{saison}' AS saison, {PHASE_SQL} AS phase, GAME_DATE::DATE AS date,
            -- Minutes non notées dans les premières saisons : NBA.com renvoie 0 partout.
            CASE WHEN (SELECT max(MIN) FROM j) > 0 THEN MIN::INTEGER END AS minutes,
            PTS::INTEGER AS points,
            FGM::INTEGER AS tirs_reussis, FGA::INTEGER AS tirs_tentes,
            FG3M::INTEGER AS trois_reussis, FG3A::INTEGER AS trois_tentes,
            FTM::INTEGER AS lf_reussis, FTA::INTEGER AS lf_tentes,
            OREB::INTEGER AS rebonds_off, DREB::INTEGER AS rebonds_def, REB::INTEGER AS rebonds,
            AST::INTEGER AS passes, STL::INTEGER AS interceptions, BLK::INTEGER AS contres,
            TOV::INTEGER AS pertes, PF::INTEGER AS fautes, PLUS_MINUS::INTEGER AS plus_moins,
            WL = 'W' AS victoire
        FROM j
        ORDER BY GAME_ID, PLAYER_ID
        """,
        "stats_match",
        annee,
    )

    # Une ligne par équipe et par match -> une ligne par match.
    # « vs. » = domicile, « @ » = extérieur. Sur terrain neutre (finale de Coupe, matchs à
    # l'étranger), les deux lignes ont « @ » : on demande l'équipe « à domicile » officielle.
    con.register("neutres", _domicile_neutre(equipes))
    n_matchs = ecrire(
        con,
        f"""
        WITH t AS (
            SELECT DISTINCT ON (GAME_ID, TEAM_ID) e.*,
                   coalesce(n.dom_id = e.TEAM_ID, MATCHUP LIKE '%vs.%') AS dom,
                   n.dom_id IS NOT NULL AS neutre
            FROM e LEFT JOIN neutres n USING (GAME_ID)
        )
        SELECT d.GAME_ID AS match_id, d.GAME_DATE::DATE AS date, '{saison}' AS saison,
               {PHASE_SQL.replace("GAME_ID", "d.GAME_ID")} AS phase,
               d.TEAM_ID::BIGINT AS equipe_dom_id, x.TEAM_ID::BIGINT AS equipe_ext_id,
               d.PTS::INTEGER AS score_dom, x.PTS::INTEGER AS score_ext,
               CASE WHEN d.MIN >= 240 THEN round((d.MIN - 240) / 25)::INTEGER END AS prolongations,
               d.neutre AS terrain_neutre
        FROM t d JOIN t x ON x.GAME_ID = d.GAME_ID AND x.TEAM_ID <> d.TEAM_ID
        WHERE d.dom AND NOT x.dom
          AND d.PTS + x.PTS > 0  -- match annulé (Boston-Indiana, 16 avril 2013) : listé à 0-0
        ORDER BY d.GAME_ID
        """,
        "matchs",
        annee,
    )
    # Tables internes pour les référentiels : noms des joueurs, sigles et noms des équipes.
    ecrire(con, "SELECT DISTINCT PLAYER_ID::INTEGER AS joueur_id, PLAYER_NAME AS nom FROM j", "_noms", annee)
    ecrire(
        con,
        f"""SELECT TEAM_ID::BIGINT AS equipe_id, {annee} AS annee,
                   mode(TEAM_ABBREVIATION) AS sigle, mode(TEAM_NAME) AS nom_complet
            FROM e WHERE left(GAME_ID, 3) = '002' GROUP BY 1""",
        "_equipes_saison",
        annee,
    )
    nb_attendu = int((equipes.groupby("GAME_ID")["PTS"].sum() > 0).sum())
    if n_matchs != nb_attendu:
        print(f"  attention {saison} : {n_matchs} matchs écrits sur {nb_attendu} (domicile ambigu)")
    return {"stats_match": n_stats, "matchs": n_matchs}
