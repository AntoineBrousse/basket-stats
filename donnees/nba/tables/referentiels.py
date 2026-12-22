"""Tables `joueurs` et `equipes` (une seule saison de fichier chacune)."""

import pandas as pd
import requests
from nba_api.stats.endpoints import commonplayerinfo, franchisehistory, playerindex

from ..sources import nbacom
from ..stockage import connexion, ecrire, motif


def _biographies(joueur_ids: list[int]) -> pd.DataFrame:
    # Une fiche déjà en cache n'est jamais redemandée, même par `maj` : relire les 5 000 joueurs
    # de l'histoire prendrait plus d'une heure à chaque mise à jour.
    lignes = []
    for i, joueur_id in enumerate(joueur_ids, 1):
        try:
            reponse = nbacom.stats(
                commonplayerinfo.CommonPlayerInfo,
                str(joueur_id),
                player_id=joueur_id,
            )
            biographies = nbacom.tableau(reponse, "CommonPlayerInfo")
            if not biographies.empty:
                lignes.append(biographies.iloc[0].to_dict())
        except (requests.RequestException, ValueError, IndexError, KeyError) as e:
            print(f"  joueur {joueur_id} : biographie indisponible ({type(e).__name__})")
        if i % 500 == 0:
            print(f"  biographies : {i}/{len(joueur_ids)}", flush=True)
    return pd.DataFrame(lignes)


def construire(rafraichir: bool = False) -> dict[str, int]:
    con = connexion()
    index = nbacom.tableau(
        nbacom.stats(playerindex.PlayerIndex, "historique", rafraichir=rafraichir, historical_nullable=1)
    )
    con.register("idx", index)
    joueur_ids = [
        ligne[0]
        for ligne in con.execute(
            f"SELECT DISTINCT joueur_id FROM '{motif('stats_match')}' ORDER BY joueur_id"
        ).fetchall()
    ]
    print(f"  biographies à vérifier : {len(joueur_ids)}")
    biographies = _biographies(joueur_ids)
    con.register("bios", biographies)
    franchises = nbacom.stats(franchisehistory.FranchiseHistory, "toutes", rafraichir=rafraichir)
    periodes = []
    for rs in franchises["resultSets"]:
        df = nbacom.tableau(franchises, rs["name"])
        if rs["name"] == "FranchiseHistory":
            # La première ligne de chaque franchise est son total toutes villes confondues.
            df = df[df.duplicated("TEAM_ID", keep="first")]
        periodes.append(df)
    con.register("fr1", periodes[0])
    con.register("fr2", periodes[1])

    n_joueurs = ecrire(
        con,
        f"""
        WITH carriere AS (
            SELECT joueur_id, min(saison) AS premiere_saison, max(saison) AS derniere_saison,
                   count(*) FILTER (phase = 'saison') AS matchs_saison
            FROM '{motif("stats_match")}' GROUP BY 1
        ),
        noms AS (SELECT joueur_id, mode(nom) AS nom FROM '{motif("_noms")}' GROUP BY 1)
        SELECT c.joueur_id,
               coalesce(nullif(trim(concat_ws(' ', i.PLAYER_FIRST_NAME, i.PLAYER_LAST_NAME)), ''), n.nom) AS nom,
               i.PLAYER_FIRST_NAME AS prenom, i.PLAYER_LAST_NAME AS nom_famille,
               nullif(i.POSITION, '') AS poste,
               nullif(i.HEIGHT, '') AS taille_pieds,
               round(2.54 * (12 * try_cast(split_part(i.HEIGHT, '-', 1) AS INTEGER)
                             + try_cast(split_part(i.HEIGHT, '-', 2) AS INTEGER)))::INTEGER AS taille_cm,
               round(0.4536 * try_cast(i.WEIGHT AS INTEGER))::INTEGER AS poids_kg,
               nullif(i.COUNTRY, '') AS pays, nullif(i.COLLEGE, '') AS universite,
               i.DRAFT_YEAR::INTEGER AS draft_annee, i.DRAFT_ROUND::INTEGER AS draft_tour,
               i.DRAFT_NUMBER::INTEGER AS draft_rang,
               c.premiere_saison, c.derniere_saison, c.matchs_saison,
               try_cast(substr(b.BIRTHDATE, 1, 10) AS DATE) AS date_naissance,
               coalesce(nullif(b.JERSEY, ''), nullif(i.JERSEY_NUMBER, '')) AS maillot,
               try_cast(b.SEASON_EXP AS INTEGER) AS experience_saison,
               nullif(b.POSITION, '') AS poste_detail,
               'https://cdn.nba.com/headshots/nba/latest/1040x760/' ||
               c.joueur_id::VARCHAR || '.png' AS portrait_url
        FROM carriere c
        LEFT JOIN idx i ON i.PERSON_ID = c.joueur_id
        LEFT JOIN noms n ON n.joueur_id = c.joueur_id
        LEFT JOIN bios b ON b.PERSON_ID = c.joueur_id
        ORDER BY c.joueur_id
        """,
        "joueurs",
    )

    # Une ligne par équipe et par période où son sigle et son nom ne changent pas.
    n_equipes = ecrire(
        con,
        f"""
        WITH s AS (
            SELECT *, lag(sigle) OVER w AS sigle_av, lag(nom_complet) OVER w AS nom_av,
                   lag(annee) OVER w AS annee_av
            FROM '{motif("_equipes_saison")}' WINDOW w AS (PARTITION BY equipe_id ORDER BY annee)
        ),
        ruptures AS (
            SELECT *, sum(CASE WHEN sigle = sigle_av AND nom_complet = nom_av AND annee = annee_av + 1
                               THEN 0 ELSE 1 END) OVER (PARTITION BY equipe_id ORDER BY annee) AS periode
            FROM s
        ),
        fr AS (SELECT * FROM fr1 UNION ALL SELECT * FROM fr2)
        SELECT r.equipe_id, min(r.annee) AS annee_debut, max(r.annee) AS annee_fin,
               any_value(r.sigle) AS sigle, any_value(r.nom_complet) AS nom_complet,
               any_value(f.TEAM_CITY) AS ville, any_value(f.TEAM_NAME) AS nom,
               'https://cdn.nba.com/logos/nba/' || r.equipe_id::VARCHAR ||
               '/primary/L/logo.svg' AS logo_url
        FROM ruptures r
        LEFT JOIN fr f ON f.TEAM_ID = r.equipe_id
             AND r.annee BETWEEN f.START_YEAR::INTEGER AND f.END_YEAR::INTEGER
             AND r.nom_complet = concat_ws(' ', f.TEAM_CITY, f.TEAM_NAME)
        GROUP BY r.equipe_id, r.periode
        ORDER BY 1, 2
        """,
        "equipes",
    )
    return {"joueurs": n_joueurs, "equipes": n_equipes}
