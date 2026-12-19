"""Les cinq sur le terrain : tables `terrain` (les 10 joueurs à chaque action) et `cinq`
(une ligne par équipe et par séquence ininterrompue avec le même cinq).

Méthode, quart-temps par quart-temps :
1. Titulaires : les joueurs qui agissent, ou qui sortent, avant d'être entrés.
2. On rejoue les remplacements dans l'ordre des actions (ceux d'un même arrêt de jeu
   ensemble), en vérifiant qu'il y a toujours exactement 5 joueurs par équipe.
3. Si ça ne tient pas (un joueur qui reste tout un quart-temps sans rien faire, un
   remplacement mal noté), on reprend tout le match avec GameRotation de NBA.com, qui
   donne les heures d'entrée et de sortie de chaque joueur.
"""

from itertools import groupby

import numpy as np
import pandas as pd
from nba_api.stats.endpoints import gamerotation

from .config import PARQUET, chemin_parquet, saison_txt
from .sources import nbacom
from .stockage import connexion, ecrire

IGNORES = {"exclusion", "temps mort", "debut periode", "fin periode", "autre"}


def _duree_periode(p: int) -> int:
    return 720 if p <= 4 else 300


def _ecoule(p: int, restant: float) -> float:
    """Secondes écoulées depuis le début du match."""
    avant = 720 * min(p - 1, 4) + 300 * max(p - 5, 0)
    return avant + _duree_periode(p) - restant


def _par_evenements(lignes, equipe_de, dom, ext):
    """Renvoie {num_action: (cinq_dom, cinq_ext)} ou None si incohérent."""
    res = {}
    for _, periode in groupby(lignes, key=lambda r: r[2]):
        periode = list(periode)
        titulaires = {dom: [], ext: []}
        entres = set()
        for r in periode:
            typ, sous, j1, j2, j3 = r[4], r[5], r[6], r[7], r[8]
            if typ in IGNORES or (typ == "faute" and sous == "technique"):
                continue
            joueurs = (j1,) if typ == "remplacement" else (j1, j2, j3)
            for j in joueurs:
                e = equipe_de.get(j)
                if e in titulaires and j not in entres and j not in titulaires[e]:
                    titulaires[e].append(j)
            if typ == "remplacement" and j2:
                entres.add(j2)
        if len(titulaires[dom]) != 5 or len(titulaires[ext]) != 5:
            return None

        sur = {dom: set(titulaires[dom]), ext: set(titulaires[ext])}
        i = 0
        while i < len(periode):
            r = periode[i]
            if r[4] != "remplacement":
                res[r[1]] = (sur[dom], sur[ext])
                i += 1
                continue
            # Tous les remplacements du même arrêt de jeu d'un coup.
            lot = []
            while i < len(periode) and periode[i][4] == "remplacement" and periode[i][3] == r[3]:
                lot.append(periode[i])
                i += 1
            sur = {dom: set(sur[dom]), ext: set(sur[ext])}
            for s in lot:
                for j, entre in ((s[6], False), (s[7], True)):
                    if not j:
                        continue
                    e = equipe_de.get(j)
                    if e not in sur:
                        return None
                    if entre:
                        sur[e].add(j)
                    else:
                        sur[e].discard(j)
            if len(sur[dom]) != 5 or len(sur[ext]) != 5:
                return None
            for s in lot:
                res[s[1]] = (sur[dom], sur[ext])
    return res


def _par_rotation(match_id, lignes, dom, ext):
    """GameRotation : heures d'entrée et de sortie (en dixièmes de seconde) de chaque joueur."""
    try:
        rep = nbacom.stats(gamerotation.GameRotation, match_id, game_id=match_id)
    except Exception as e:
        print(f"    {match_id} : GameRotation indisponible ({type(e).__name__})")
        return None
    passages = pd.concat([nbacom.tableau(rep, indice=i) for i in range(len(rep["resultSets"]))])
    if passages.empty:
        return None
    passages = [(int(p.TEAM_ID), int(p.PERSON_ID), p.IN_TIME_REAL / 10, p.OUT_TIME_REAL / 10)
                for p in passages.itertuples()]
    res = {}
    remplacement_vu = set()  # (période, horloge) où un remplacement a déjà eu lieu
    for r in lignes:
        p, restant = r[2], r[3]
        if r[4] == "remplacement":
            remplacement_vu.add((p, restant))
        t = _ecoule(p, restant)
        debut_periode = restant == _duree_periode(p)
        apres = debut_periode or (p, restant) in remplacement_vu
        cinq = None
        for regle in ((apres, not apres) if not debut_periode else (True,)):
            if regle:  # après les changements de cet arrêt de jeu
                sur = [(e, j) for e, j, a, b in passages if a <= t < b]
            else:
                sur = [(e, j) for e, j, a, b in passages if a < t <= b]
            d = {j for e, j in sur if e == dom}
            x = {j for e, j in sur if e == ext}
            if len(d) == 5 and len(x) == 5:
                cinq = (d, x)
                break
        if cinq is not None:
            res[r[1]] = cinq
    return res


def construire(annee: int) -> dict:
    con = connexion()
    lignes = con.execute(f"""
        SELECT match_id, num_action, quart_temps, secondes_restantes, type, sous_type,
               joueur1_id, joueur2_id, joueur3_id
        FROM '{chemin_parquet('actions', annee)}' ORDER BY match_id, ordre
    """).fetchall()
    equipe_de = {}
    for m, j, e in con.execute(
        f"SELECT match_id, joueur_id, equipe_id FROM '{chemin_parquet('stats_match', annee)}'"
    ).fetchall():
        equipe_de.setdefault(m, {})[j] = e
    equipes = {m: (d, x) for m, d, x in con.execute(
        f"SELECT match_id, equipe_dom_id, equipe_ext_id FROM '{chemin_parquet('matchs', annee)}'"
    ).fetchall()}

    sortie, methodes = [], {"evenements": 0, "rotation": 0, "echec": 0}
    actions_sans = 0
    for gid, match in groupby(lignes, key=lambda r: r[0]):
        match = list(match)
        if gid not in equipes:
            continue
        dom, ext = equipes[gid]
        res = _par_evenements(match, equipe_de.get(gid, {}), dom, ext)
        methode = "evenements"
        if res is None:
            res = _par_rotation(gid, match, dom, ext)
            methode = "rotation" if res else "echec"
        methodes[methode] += 1
        res = res or {}
        actions_sans += len(match) - len(res)
        for r in match:
            if r[1] in res:
                d, x = res[r[1]]
                sortie.append((gid, r[1], *sorted(d), *sorted(x), methode))

    cols = ["match_id", "num_action", "d1", "d2", "d3", "d4", "d5", "x1", "x2", "x3", "x4", "x5", "methode"]
    df = pd.DataFrame(sortie, columns=cols)
    con.register("t", df)
    n = ecrire(
        con,
        """SELECT match_id, num_action::INTEGER AS num_action,
                  [d1, d2, d3, d4, d5]::INTEGER[] AS terrain_dom,
                  [x1, x2, x3, x4, x5]::INTEGER[] AS terrain_ext, methode
           FROM t ORDER BY match_id, num_action""",
        "terrain",
        annee,
    )
    con.unregister("t")
    n_cinq = _sequences(con, annee)
    return {"actions_avec_cinq": n, "actions_sans": actions_sans, "sequences": n_cinq, **methodes}


def _sequences(con, annee: int) -> int:
    """Table `cinq` : séquences ininterrompues avec le même cinq, par équipe."""
    return ecrire(
        con,
        f"""
        WITH a AS (
            SELECT a.match_id, a.ordre, a.quart_temps, a.secondes_restantes, a.type, a.points,
                   a.equipe_id AS equipe_action, m.equipe_dom_id, m.equipe_ext_id, m.phase,
                   t.terrain_dom, t.terrain_ext
            FROM '{chemin_parquet('actions', annee)}' a
            JOIN '{chemin_parquet('terrain', annee)}' t USING (match_id, num_action)
            JOIN '{chemin_parquet('matchs', annee)}' m USING (match_id)
        ),
        l AS (
            SELECT match_id, phase, ordre, quart_temps, secondes_restantes, type, points, equipe_action,
                   equipe_dom_id AS equipe_id, equipe_ext_id AS adversaire_id,
                   terrain_dom AS joueurs, terrain_ext AS adversaires FROM a
            UNION ALL
            SELECT match_id, phase, ordre, quart_temps, secondes_restantes, type, points, equipe_action,
                   equipe_ext_id, equipe_dom_id, terrain_ext, terrain_dom FROM a
        ),
        c AS (
            SELECT *, joueurs IS DISTINCT FROM lag(joueurs) OVER w
                      OR quart_temps IS DISTINCT FROM lag(quart_temps) OVER w AS change
            FROM l WINDOW w AS (PARTITION BY match_id, equipe_id ORDER BY ordre)
        ),
        s AS (
            SELECT *, sum(change::INTEGER) OVER (PARTITION BY match_id, equipe_id ORDER BY ordre) AS sequence
            FROM c
        ),
        g AS (
            SELECT match_id, equipe_id, sequence, any_value(phase) AS phase,
                   any_value(adversaire_id) AS adversaire_id, any_value(quart_temps) AS quart_temps,
                   any_value(joueurs) AS joueurs,
                   max(secondes_restantes) AS debut,
                   sum(points) FILTER (type IN ('tir', 'lancer franc') AND equipe_action = equipe_id) AS points_pour,
                   sum(points) FILTER (type IN ('tir', 'lancer franc') AND equipe_action = adversaire_id) AS points_contre
            FROM s GROUP BY ALL
        )
        SELECT match_id, '{saison_txt(annee)}' AS saison, phase, equipe_id, adversaire_id, quart_temps,
               sequence, joueurs, debut,
               coalesce(lead(debut) OVER (PARTITION BY match_id, equipe_id, quart_temps ORDER BY sequence), 0) AS fin,
               debut - coalesce(lead(debut) OVER (PARTITION BY match_id, equipe_id, quart_temps ORDER BY sequence), 0)
                   AS duree_secondes,
               coalesce(points_pour, 0) AS points_pour, coalesce(points_contre, 0) AS points_contre
        FROM g ORDER BY match_id, equipe_id, sequence
        """,
        "cinq",
        annee,
    )
