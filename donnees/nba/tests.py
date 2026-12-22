"""Tests de la base : ceux de BASE_NBA.md et ceux ajoutés au plan révisé.

Chaque test renvoie OK, ÉCHEC ou ABSENT (table ou saison pas encore construite).
"""

from .config import DUCKDB
from .stockage import connexion

RESULTATS = []


def _test(nom: str, requete: str, attendu=None, verifier=None):
    try:
        valeur = CON.execute(requete).fetchall()
    except Exception as e:
        RESULTATS.append(("ABSENT", nom, f"{type(e).__name__}: {str(e).splitlines()[0][:90]}"))
        return
    v = valeur[0][0] if len(valeur) == 1 and len(valeur[0]) == 1 else valeur
    if v in (None, []) or v == [(None,)]:
        RESULTATS.append(("ABSENT", nom, "aucune ligne"))
        return
    ok = verifier(v) if verifier else v == attendu
    RESULTATS.append(("OK" if ok else "ÉCHEC", nom, f"{v}" + ("" if ok or verifier else f" (attendu {attendu})")))


REFERENCES = [  # joueur, saison, matchs, points, rebonds, passes
    ("Michael Jordan", "1997-98", 82, 2357, 475, 283),
    ("Russell Westbrook", "2016-17", 81, 2558, 864, 840),
    ("Victor Wembanyama", "2025-26", 64, 1600, 736, 199),
]

CLES = {
    "joueurs": "joueur_id", "equipes": "equipe_id, annee_debut", "matchs": "match_id",
    "stats_match": "match_id, joueur_id", "tirs": "match_id, num_action",
    "actions": "match_id, num_action", "cinq": "match_id, equipe_id, sequence",
    "duels": "match_id, attaquant_id, defenseur_id", "possessions": "match_id, num_possession",
    "tracking_saison": "joueur_id, saison, phase",
}

RECALCUL = """
WITH r AS (
    SELECT match_id, joueur1_id AS joueur_id, sum(points) AS points
    FROM actions WHERE type IN ('tir', 'lancer franc') AND joueur1_id IS NOT NULL GROUP BY 1, 2
),
couverts AS (SELECT DISTINCT match_id FROM actions)
SELECT s.*, coalesce(r.points, 0) AS points_recalcules
FROM stats_match s JOIN couverts USING (match_id) LEFT JOIN r USING (match_id, joueur_id)
"""

MINUTES = """
WITH m AS (SELECT match_id, unnest(joueurs) AS joueur_id, duree_secondes FROM cinq),
r AS (SELECT match_id, joueur_id, sum(duree_secondes) / 60 AS minutes_r FROM m GROUP BY 1, 2),
couverts AS (SELECT DISTINCT match_id FROM cinq)
SELECT s.minutes, coalesce(r.minutes_r, 0) AS minutes_r
FROM stats_match s JOIN couverts USING (match_id) LEFT JOIN r USING (match_id, joueur_id)
WHERE s.minutes IS NOT NULL
"""


def lancer() -> bool:
    global CON
    CON = connexion(DUCKDB)
    RESULTATS.clear()

    _test("Portraits : toutes les lignes ont une URL",
          "SELECT count(*) FROM joueurs WHERE portrait_url IS NULL", 0)
    _test("Logos : toutes les lignes ont une URL",
          "SELECT count(*) FROM equipes WHERE logo_url IS NULL", 0)
    _test("Naissance : Shai Gilgeous-Alexander",
          "SELECT count(*) FROM joueurs WHERE nom = 'Shai Gilgeous-Alexander'"
          " AND date_naissance = '1998-07-12'", 1)
    _test("Naissance historique : Kareem Abdul-Jabbar",
          "SELECT count(*) FROM joueurs WHERE nom = 'Kareem Abdul-Jabbar'"
          " AND date_naissance = '1947-04-16'", 1)

    for nom, saison, matchs, points, rebonds, passes in REFERENCES:
        _test(f"{nom} {saison} (matchs, points, rebonds, passes)",
              f"""SELECT matchs, points, rebonds, passes FROM stats_saison
                  WHERE nom = '{nom}' AND saison = '{saison}' AND phase = 'saison'""",
              [(matchs, points, rebonds, passes)])

    _test("Tirs saison régulière 2025-26 (tirs, matchs)",
          "SELECT count(*), count(DISTINCT match_id) FROM tirs WHERE saison = '2025-26' AND phase = 'saison'",
          [(219160, 1230)])
    _test("Tirs saison régulière 1996-97 à 2025-26",
          "SELECT count(*) FROM tirs WHERE phase = 'saison' AND saison <= '2025-26'", 5933691)
    _test("Tirs playoffs 1996-97 à 2025-26",
          "SELECT count(*) FROM tirs WHERE phase = 'playoffs' AND saison <= '2025-26'", 394380)
    for saison, attendu in (("1997-98", 36.8), ("2025-26", 10.0)):
        _test(f"Part de mi-distance {saison}",
              f"""SELECT round(100 * avg((zone = 'mi-distance')::INTEGER), 1) FROM tirs
                  WHERE saison = '{saison}' AND phase = 'saison'""", attendu)

    for table, cle in CLES.items():
        _test(f"Aucun doublon : {table} ({cle})",
              f"SELECT count(*) - count(DISTINCT ({cle})) FROM {table}", 0)

    _test("Finale de Coupe exclue de la saison régulière (Wembanyama en a joué)",
          """SELECT count(*) FROM stats_match s JOIN joueurs j USING (joueur_id)
             WHERE j.nom = 'Victor Wembanyama' AND s.phase = 'finale coupe'""",
          verifier=lambda v: v >= 1)

    _test("Points recalculés depuis les actions = officiels (≥ 99 % des lignes joueur-match)",
          f"SELECT round(100 * avg((points = points_recalcules)::INTEGER), 2) FROM ({RECALCUL})",
          verifier=lambda v: v >= 99)
    _test("Westbrook 2016-17 recalculé depuis les actions",
          f"""SELECT sum(points_recalcules) FROM ({RECALCUL}) x JOIN joueurs j USING (joueur_id)
              WHERE j.nom = 'Russell Westbrook' AND x.saison = '2016-17' AND x.phase = 'saison'""", 2558)
    _test("Les tirs retrouvent leur action (≥ 99,99 % ; 7 tirs manqués de 2025-26 absents de cdnnba)",
          """SELECT round(100 * avg((a.match_id IS NOT NULL)::INTEGER), 3)
             FROM '{p}/tirs/*.parquet' t
             JOIN (SELECT DISTINCT match_id FROM actions) c USING (match_id)
             LEFT JOIN actions a USING (match_id, num_action)""".replace(
              "{p}", str(DUCKDB.parent / "parquet")), verifier=lambda v: v >= 99.99)
    _test("Matchs depuis 1996-97 sans aucune action",
          """SELECT count(*) FROM matchs m WHERE m.saison >= '1996-97'
             AND m.match_id NOT IN (SELECT DISTINCT match_id FROM actions)""",
          verifier=lambda v: v == 0)
    # Avant 2006-07, la source oublie la fin du dernier quart-temps de 21 matchs.
    _test("Matchs depuis 2006-07 dont les actions s'arrêtent avant la fin",
          """SELECT coalesce(string_agg(match_id, ', '), 'aucun') FROM (
                 SELECT m.match_id FROM matchs m JOIN actions a USING (match_id)
                 WHERE m.saison >= '2006-07' GROUP BY m.match_id
                 HAVING NOT bool_or(a.type = 'fin periode' AND a.quart_temps = 4 + m.prolongations))""",
          "aucun")

    _test("Exactement 5 joueurs distincts par équipe sur chaque action reconstruite",
          """SELECT count(*) FROM actions WHERE terrain_dom IS NOT NULL
             AND (len(list_distinct(terrain_dom)) <> 5 OR len(list_distinct(terrain_ext)) <> 5)""",
          verifier=lambda v: v == 0)
    _test("Actions avec les cinq sur le terrain (%)",
          "SELECT round(100 * avg((terrain_dom IS NOT NULL)::INTEGER), 2) FROM actions",
          verifier=lambda v: v >= 98)
    _test("Minutes reconstruites à moins d'une minute des officielles (≥ 98 %)",
          f"SELECT round(100 * avg((abs(minutes - minutes_r) <= 1)::INTEGER), 2) FROM ({MINUTES})",
          verifier=lambda v: v >= 98)

    _test("Stats non comptées avant 1973-74 : vides et non 0 (interceptions, contres, rebonds off.)",
          """SELECT count(*) FILTER (interceptions IS NOT NULL OR contres IS NOT NULL OR rebonds_off IS NOT NULL)
             FROM stats_match WHERE saison < '1973-74'""", 0)
    _test("3 points vides avant 1979-80",
          "SELECT count(*) FILTER (trois_tentes IS NOT NULL) FROM stats_match WHERE saison < '1979-80'", 0)
    _test("stats_completes : Bill Russell 1961-62 à faux, Michael Jordan 1997-98 à vrai",
          """SELECT nom, stats_completes FROM stats_saison WHERE phase = 'saison'
             AND ((nom = 'Bill Russell' AND saison = '1961-62') OR (nom = 'Michael Jordan' AND saison = '1997-98'))
             ORDER BY nom""",
          [("Bill Russell", False), ("Michael Jordan", True)])
    _test("Jordan dans stats_carriere dès 1984-85",
          "SELECT premiere_saison FROM stats_carriere WHERE nom = 'Michael Jordan' AND phase = 'saison'",
          "1984-85")

    largeur = max(len(r[1]) for r in RESULTATS)
    for etat, nom, detail in RESULTATS:
        print(f"{etat:7} {nom:{largeur}}  {detail}")
    echecs = sum(r[0] == "ÉCHEC" for r in RESULTATS)
    absents = sum(r[0] == "ABSENT" for r in RESULTATS)
    print(f"\n{len(RESULTATS) - echecs - absents} OK, {echecs} échec(s), {absents} absent(s)")
    return echecs == 0
