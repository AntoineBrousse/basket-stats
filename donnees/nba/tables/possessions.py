"""Table `possessions` : une possession par ligne (fichiers `pbpstats` de GitHub, 2000-2024).

Rien après 2024-25 : ni le dépôt GitHub ni NBA.com ne fournissent ce découpage.
Le fichier donne l'équipe en défense (OPPONENT, son sigle) : l'équipe en attaque est l'autre.
"""

from ..config import PARQUET, chemin_parquet, saison_txt
from ..sources import github
from ..stockage import connexion, ecrire

HORLOGE = "(split_part({c}, ':', 1)::INTEGER * 60 + split_part({c}, ':', 2)::DOUBLE)"


def construire(annee: int) -> dict:
    if not github.existe("pbpstats", annee):
        return {}
    con = connexion()
    con.execute("CREATE TABLE p (GAMEID VARCHAR, PERIOD VARCHAR, STARTTIME VARCHAR, ENDTIME VARCHAR, "
                "STARTTYPE VARCHAR, STARTSCOREDIFFERENTIAL VARCHAR, OPPONENT VARCHAR, FG2A VARCHAR, "
                "FG2M VARCHAR, FG3A VARCHAR, FG3M VARCHAR, SHOOTINGFOULSDRAWN VARCHAR, "
                "NONSHOOTINGFOULSTHATRESULTEDINFTS VARCHAR, OFFENSIVEREBOUNDS VARCHAR, TURNOVERS VARCHAR)").fetchall()
    for po in (False, True):
        with github.csv("pbpstats", annee, po) as f:
            if f is not None:
                con.execute(f"""INSERT INTO p SELECT GAMEID, PERIOD, STARTTIME, ENDTIME, STARTTYPE,
                    STARTSCOREDIFFERENTIAL, OPPONENT, FG2A, FG2M, FG3A, FG3M, SHOOTINGFOULSDRAWN,
                    NONSHOOTINGFOULSTHATRESULTEDINFTS, OFFENSIVEREBOUNDS, TURNOVERS
                    FROM read_csv('{f}', all_varchar = true)""").fetchall()
    n = ecrire(
        con,
        f"""
        WITH m AS (
            SELECT m.*, d.sigle AS sigle_dom, x.sigle AS sigle_ext
            FROM '{chemin_parquet('matchs', annee)}' m
            LEFT JOIN '{chemin_parquet('_equipes_saison', annee)}' d ON d.equipe_id = m.equipe_dom_id
            LEFT JOIN '{chemin_parquet('_equipes_saison', annee)}' x ON x.equipe_id = m.equipe_ext_id
        ),
        p AS (  -- le fichier répète la possession pour chaque action vidéo qu'elle contient
            SELECT DISTINCT lpad(GAMEID, 10, '0') AS match_id, PERIOD::INTEGER AS quart_temps,
                   {HORLOGE.format(c="STARTTIME")} AS debut, {HORLOGE.format(c="ENDTIME")} AS fin, *
            FROM p
        )
        SELECT p.match_id,
               row_number() OVER (PARTITION BY p.match_id ORDER BY p.quart_temps, p.debut DESC, p.fin DESC)
                   AS num_possession,
               '{saison_txt(annee)}' AS saison, m.phase, p.quart_temps, p.debut, p.fin,
               CASE WHEN p.OPPONENT = m.sigle_dom THEN m.equipe_ext_id
                    WHEN p.OPPONENT = m.sigle_ext THEN m.equipe_dom_id END AS equipe_attaque_id,
               CASE WHEN p.OPPONENT = m.sigle_dom THEN m.equipe_dom_id
                    WHEN p.OPPONENT = m.sigle_ext THEN m.equipe_ext_id END AS equipe_defense_id,
               p.STARTTYPE AS type_debut, p.STARTSCOREDIFFERENTIAL::INTEGER AS ecart_debut,
               p.FG2A::INTEGER AS tirs2_tentes, p.FG2M::INTEGER AS tirs2_reussis,
               p.FG3A::INTEGER AS trois_tentes, p.FG3M::INTEGER AS trois_reussis,
               p.SHOOTINGFOULSDRAWN::INTEGER AS fautes_tir_obtenues,
               p.NONSHOOTINGFOULSTHATRESULTEDINFTS::INTEGER AS fautes_lancers_obtenues,
               p.OFFENSIVEREBOUNDS::INTEGER AS rebonds_off, p.TURNOVERS::INTEGER AS pertes
        FROM p LEFT JOIN m USING (match_id)
        ORDER BY p.match_id, num_possession
        """,
        "possessions",
        annee,
    )
    sans_equipe = con.execute(
        f"SELECT count(*) FILTER (equipe_attaque_id IS NULL) FROM '{chemin_parquet('possessions', annee)}'"
    ).fetchall()[0][0]
    return {"possessions": n, "sans_equipe": sans_equipe}
