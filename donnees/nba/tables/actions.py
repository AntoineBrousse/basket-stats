"""Table `actions` : une action de jeu par ligne, trois formats sources ramenés à un seul.

- `nbastats` (GitHub, 1996-2024) : format PlayByPlayV2, avec les identifiants des
  joueurs 1, 2 et 3 de chaque action.
- `cdnnba` (GitHub, 2025-26) : format cdn.nba.com, avec passeur, intercepteur, contreur.
- `v3` (NBA.com, PlayByPlayV3) : la saison en cours et les matchs absents des fichiers
  (play-in, finales de Coupe). Le passeur et le joueur qui entre n'y sont donnés que par
  leur nom : on les retrouve parmi les joueurs du match.

Rôle des joueurs selon le type d'action (le même pour les trois sources) :
  tir           joueur1 tireur, joueur2 passeur (tir réussi), joueur3 contreur (tir manqué)
  lancer franc  joueur1 tireur
  rebond        joueur1 rebondeur (vide pour un rebond d'équipe)
  perte         joueur1 joueur qui perd le ballon (vide si perte d'équipe), joueur2 intercepteur
  faute         joueur1 fautif, joueur2 joueur qui subit la faute
  remplacement  joueur1 sortant, joueur2 entrant (une ligne par joueur dans cdnnba)
  entre-deux    joueur1 et joueur2 sauteurs, joueur3 joueur qui récupère
"""

import re
import unicodedata

import pandas as pd
from nba_api.stats.endpoints import playbyplayv3

from ..config import PARQUET, SAISON_EN_COURS, chemin_parquet, saison_txt
from ..sources import github, nbacom
from ..stockage import connexion, ecrire

SCHEMA = """
    match_id VARCHAR, num_action INTEGER, quart_temps INTEGER, secondes_restantes DOUBLE,
    type VARCHAR, sous_type VARCHAR, equipe_id BIGINT,
    joueur1_id INTEGER, joueur2_id INTEGER, joueur3_id INTEGER,
    reussi BOOLEAN, points INTEGER, score_dom INTEGER, score_ext INTEGER,
    description VARCHAR, source VARCHAR, ordre_source BIGINT
"""
COLONNES = [c.split()[0] for c in SCHEMA.replace("\n", " ").split(",")]

# ---------------------------------------------------------------- nbastats (V2)

V2 = """
WITH v AS (
    SELECT *, concat_ws(' | ', HOMEDESCRIPTION, NEUTRALDESCRIPTION, VISITORDESCRIPTION) AS d
    FROM read_csv('{fichier}', all_varchar = true)
)
SELECT lpad(GAME_ID, 10, '0'), EVENTNUM::INTEGER, PERIOD::INTEGER,
    split_part(PCTIMESTRING, ':', 1)::INTEGER * 60 + split_part(PCTIMESTRING, ':', 2)::INTEGER,
    CASE EVENTMSGTYPE WHEN '1' THEN 'tir' WHEN '2' THEN 'tir' WHEN '3' THEN 'lancer franc'
        WHEN '4' THEN 'rebond' WHEN '5' THEN 'perte' WHEN '6' THEN 'faute' WHEN '7' THEN 'violation'
        WHEN '8' THEN 'remplacement' WHEN '9' THEN 'temps mort' WHEN '10' THEN 'entre-deux'
        WHEN '11' THEN 'exclusion' WHEN '12' THEN 'debut periode' WHEN '13' THEN 'fin periode'
        ELSE 'autre' END,
    CASE WHEN EVENTMSGTYPE = '6' THEN CASE
            WHEN EVENTMSGACTIONTYPE = '2' THEN 'tir'
            WHEN EVENTMSGACTIONTYPE IN ('4', '26') THEN 'offensive'
            WHEN EVENTMSGACTIONTYPE IN ('14', '15') THEN 'flagrante'
            WHEN EVENTMSGACTIONTYPE IN ('11', '12', '13', '16', '17', '18', '19', '25', '30') THEN 'technique'
            ELSE 'personnelle' END
         WHEN EVENTMSGTYPE = '4' THEN NULL  -- offensif / défensif calculé plus loin
         ELSE EVENTMSGACTIONTYPE END,
    CASE WHEN PERSON1TYPE IN ('4', '5') THEN PLAYER1_TEAM_ID
         WHEN PERSON1TYPE IN ('2', '3') THEN PLAYER1_ID END::BIGINT,
    CASE WHEN PERSON1TYPE IN ('4', '5') THEN PLAYER1_ID END::INTEGER,
    CASE WHEN PERSON2TYPE IN ('4', '5') THEN PLAYER2_ID END::INTEGER,
    CASE WHEN PERSON3TYPE IN ('4', '5') THEN PLAYER3_ID END::INTEGER,
    -- Un lancer franc n'est réussi que si la source note un score sur l'action.
    CASE EVENTMSGTYPE WHEN '1' THEN true WHEN '2' THEN false
        WHEN '3' THEN d NOT ILIKE '%MISS %' AND SCORE IS NOT NULL END,
    CASE WHEN EVENTMSGTYPE = '1' THEN CASE WHEN d LIKE '%3PT%' THEN 3 ELSE 2 END
         WHEN EVENTMSGTYPE = '3' AND d NOT ILIKE '%MISS %' AND SCORE IS NOT NULL THEN 1 ELSE 0 END,
    nullif(trim(split_part(SCORE, '-', 2)), '')::INTEGER,
    nullif(trim(split_part(SCORE, '-', 1)), '')::INTEGER,
    d, 'nbastats', EVENTNUM::BIGINT
FROM v
"""

# ---------------------------------------------------------------- cdnnba

HORLOGE = """(coalesce(regexp_extract({c}, 'PT(\\d+)M', 1), '0')::INTEGER * 60
             + coalesce(nullif(regexp_extract({c}, 'M([\\d.]+)S', 1), ''), '0')::DOUBLE)"""

CDN = f"""
WITH c AS (SELECT * FROM read_csv('{{fichier}}', all_varchar = true)
           WHERE actionType NOT IN ('steal', 'block'))  -- déjà portés par la perte et le tir
SELECT lpad(gameId, 10, '0'), actionNumber::INTEGER, period::INTEGER, {HORLOGE.format(c="clock")},
    CASE actionType WHEN '2pt' THEN 'tir' WHEN '3pt' THEN 'tir' WHEN 'freethrow' THEN 'lancer franc'
        WHEN 'rebound' THEN 'rebond' WHEN 'turnover' THEN 'perte' WHEN 'foul' THEN 'faute'
        WHEN 'violation' THEN 'violation' WHEN 'substitution' THEN 'remplacement'
        WHEN 'timeout' THEN 'temps mort' WHEN 'jumpball' THEN 'entre-deux' WHEN 'ejection' THEN 'exclusion'
        WHEN 'period' THEN CASE subType WHEN 'start' THEN 'debut periode' ELSE 'fin periode' END
        ELSE 'autre' END,
    CASE actionType
        WHEN 'foul' THEN CASE
            WHEN subType = 'technical' THEN 'technique'
            WHEN descriptor LIKE 'flagrant%' THEN 'flagrante'
            WHEN subType = 'offensive' THEN 'offensive'
            WHEN descriptor = 'shooting' THEN 'tir' ELSE 'personnelle' END
        WHEN 'rebound' THEN CASE subType WHEN 'offensive' THEN 'offensif' WHEN 'defensive' THEN 'defensif' END
        WHEN 'substitution' THEN CASE subType WHEN 'in' THEN 'entree' ELSE 'sortie' END
        ELSE subType END,
    nullif(teamId, '0')::BIGINT,
    CASE WHEN actionType = 'jumpball' THEN jumpBallWonPersonId
         WHEN actionType = 'substitution' AND subType = 'in' THEN NULL
         ELSE nullif(personId, '0') END::INTEGER,
    CASE actionType WHEN '2pt' THEN assistPersonId WHEN '3pt' THEN assistPersonId
        WHEN 'turnover' THEN stealPersonId WHEN 'foul' THEN foulDrawnPersonId
        WHEN 'jumpball' THEN jumpBallLostPersonId
        WHEN 'substitution' THEN CASE WHEN subType = 'in' THEN personId END END::INTEGER,
    CASE actionType WHEN '2pt' THEN blockPersonId WHEN '3pt' THEN blockPersonId
        WHEN 'jumpball' THEN jumpBallRecoverdPersonId END::INTEGER,
    CASE WHEN actionType IN ('2pt', '3pt', 'freethrow') THEN shotResult = 'Made' END,
    CASE WHEN shotResult = 'Made' THEN CASE actionType WHEN '2pt' THEN 2 WHEN '3pt' THEN 3
                                                       WHEN 'freethrow' THEN 1 ELSE 0 END ELSE 0 END,
    scoreHome::INTEGER, scoreAway::INTEGER, description, 'cdnnba', orderNumber::BIGINT
FROM c
"""

# ---------------------------------------------------------------- PlayByPlayV3

TYPES_V3 = {
    "Made Shot": "tir", "Missed Shot": "tir", "Free Throw": "lancer franc", "Rebound": "rebond",
    "Turnover": "perte", "Foul": "faute", "Violation": "violation", "Substitution": "remplacement",
    "Timeout": "temps mort", "Jump Ball": "entre-deux", "Ejection": "exclusion",
}
RE_SUB = re.compile(r"SUB: (.+?) FOR (.+)$")
RE_PASSE = re.compile(r"\(([^()]+?) \d+ AST\)")


def _faute_v3(sous: str) -> str:
    s = (sous or "").lower()
    if "technical" in s or "3 second" in s or "delay" in s:
        return "technique"
    if "flagrant" in s:
        return "flagrante"
    if "offensive" in s:
        return "offensive"
    if "shooting" in s:
        return "tir"
    return "personnelle"


def _cle(nom: str, suffixe: bool = True) -> str:
    """Nom sans accents ni majuscules : « Schröder » = « Schroder ».
    Avec suffixe=False, on retire aussi Jr., Sr., II, III, IV : « Butler III » = « Butler »."""
    s = unicodedata.normalize("NFKD", nom or "").encode("ascii", "ignore").decode().lower().strip()
    return s if suffixe else re.sub(r"\s+(jr\.?|sr\.?|ii|iii|iv)$", "", s)


def _secondes(horloge: str) -> float:
    m = re.match(r"PT(\d+)M([\d.]+)S", horloge or "")
    return int(m.group(1)) * 60 + float(m.group(2)) if m else None


def _v3(match_id: str, effectif: pd.DataFrame, rafraichir: bool) -> tuple[pd.DataFrame, int]:
    """Un match au format PlayByPlayV3 -> colonnes communes. Renvoie aussi le nombre de
    noms (passeur, entrant) qu'on n'a pas pu relier à un joueur."""
    rep = nbacom.stats(playbyplayv3.PlayByPlayV3, match_id, rafraichir=rafraichir, game_id=match_id)
    acts = rep["game"]["actions"]
    # Noms -> identifiant, par équipe : ceux vus dans les actions, puis l'effectif du match.
    # Deux index : nom exact (« Williams III ») et nom sans suffixe (« Butler III » -> « butler »).
    exact: dict[tuple[int, str], set[int]] = {}
    sans: dict[tuple[int, str], set[int]] = {}
    for a in acts:
        if a["personId"] and a["personId"] < 1_000_000_000 and a["teamId"]:
            for n in (a["playerName"], a["playerNameI"]):
                if n:
                    exact.setdefault((a["teamId"], _cle(n)), set()).add(a["personId"])
                    sans.setdefault((a["teamId"], _cle(n, False)), set()).add(a["personId"])
    effectif = effectif.fillna({"prenom": "", "nom_famille": ""})
    for e in effectif.itertuples():
        for n in (e.nom_famille, f"{e.prenom[:1]}. {e.nom_famille}"):
            if e.nom_famille:
                for index, cle in ((exact, _cle(n)), (sans, _cle(n, False))):
                    if (e.equipe_id, cle) not in index:
                        index[(e.equipe_id, cle)] = {e.joueur_id}
    inconnus = 0

    def qui(equipe, nom):
        nonlocal inconnus
        ids = exact.get((equipe, _cle(nom)))
        if not ids or len(ids) > 1:
            ids = sans.get((equipe, _cle(nom, False)))
        if not ids or len(ids) > 1:
            # « Jay. Williams » : début du prénom + nom, quand deux joueurs ont le même nom.
            if m := re.match(r"^(\w+)\. (.+)$", nom.strip()):
                debut, famille = _cle(m.group(1)), _cle(m.group(2))
                ids = {e.joueur_id for e in effectif.itertuples() if e.equipe_id == equipe
                       and _cle(e.nom_famille) == famille and _cle(e.prenom).startswith(debut)}
        if ids and len(ids) == 1:
            return next(iter(ids))
        inconnus += 1
        return None

    lignes, derniere_perte, dernier_echec = [], None, None
    for a in acts:
        t, desc, pid, eq = a["actionType"], a["description"] or "", a["personId"], a["teamId"]
        sec = _secondes(a["clock"])
        if t == "" and ("STEAL" in desc or "BLOCK" in desc):
            # Interception ou contre : on le reporte sur la perte ou le tir manqué juste avant.
            cible = derniere_perte if "STEAL" in desc else dernier_echec
            if cible is not None and cible["quart_temps"] == a["period"]:
                cible["joueur2_id" if "STEAL" in desc else "joueur3_id"] = pid
            continue
        joueur = pid if pid and pid < 1_000_000_000 else None
        equipe = eq or (pid if pid and pid >= 1_000_000_000 else None)
        l = {
            "match_id": match_id, "num_action": a["actionNumber"], "quart_temps": a["period"],
            "secondes_restantes": sec, "type": TYPES_V3.get(t, "autre"), "sous_type": a["subType"] or None,
            "equipe_id": equipe, "joueur1_id": joueur, "joueur2_id": None, "joueur3_id": None,
            "reussi": None, "points": 0, "score_dom": int(a["scoreHome"]) if a["scoreHome"] else None,
            "score_ext": int(a["scoreAway"]) if a["scoreAway"] else None, "description": desc, "source": "v3",
            "ordre_source": a["actionNumber"],
        }
        if t == "period":
            l["type"] = "debut periode" if a["subType"] == "start" else "fin periode"
        elif t in ("Made Shot", "Missed Shot"):
            l["reussi"] = t == "Made Shot"
            l["points"] = (3 if "3PT" in desc else 2) if l["reussi"] else 0
            if l["reussi"] and (m := RE_PASSE.search(desc)):
                l["joueur2_id"] = qui(eq, m.group(1))
            if not l["reussi"]:
                dernier_echec = l
        elif t == "Free Throw":
            l["reussi"] = not desc.startswith("MISS")
            l["points"] = int(l["reussi"])
            if not l["reussi"]:
                dernier_echec = l
        elif t == "Turnover":
            derniere_perte = l
        elif t == "Foul":
            l["sous_type"] = _faute_v3(a["subType"])
        elif t == "Rebound":
            l["sous_type"] = None
        elif t == "Substitution" and (m := RE_SUB.match(desc)):
            l["joueur2_id"] = qui(eq, m.group(1))
        lignes.append(l)
    return pd.DataFrame(lignes, columns=COLONNES), inconnus


# ---------------------------------------------------------------- assemblage


def construire(annee: int, rafraichir: bool = False) -> dict:
    con = connexion()
    con.execute(f"CREATE TABLE a ({SCHEMA})").fetchall()
    saison = saison_txt(annee)

    if annee < SAISON_EN_COURS:
        famille, sql = ("nbastats", V2) if github.existe("nbastats", annee) else ("cdnnba", CDN)
        for po in (False, True):
            with github.csv(famille, annee, po) as f:
                if f is not None:
                    con.execute(f"INSERT INTO a {sql.format(fichier=f)}").fetchall()

    # Matchs sans fichier GitHub : on les lit sur NBA.com (PlayByPlayV3).
    con.execute(f"CREATE TABLE m AS SELECT * FROM '{chemin_parquet('matchs', annee)}'").fetchall()
    manquants = [r[0] for r in con.execute(
        "SELECT match_id FROM m WHERE match_id NOT IN (SELECT DISTINCT match_id FROM a) ORDER BY 1"
    ).fetchall()]
    inconnus = 0
    if manquants:
        print(f"  {saison} : {len(manquants)} matchs lus sur NBA.com (PlayByPlayV3)")
        effectifs = con.execute(f"""
            SELECT s.match_id, s.equipe_id, s.joueur_id, j.prenom, j.nom_famille
            FROM '{chemin_parquet('stats_match', annee)}' s
            LEFT JOIN '{PARQUET / 'joueurs.parquet'}' j USING (joueur_id)
        """).df()
        par_match = dict(tuple(effectifs.groupby("match_id")))
        for i, gid in enumerate(manquants, 1):
            # Un match terminé ne change plus : jamais relu, même pendant une mise à jour.
            df, n = _v3(gid, par_match.get(gid, effectifs.iloc[0:0]), False)
            inconnus += n
            if len(df):
                con.register("df", df)
                con.execute("INSERT INTO a SELECT * FROM df").fetchall()
                con.unregister("df")
            if i % 100 == 0:
                print(f"    {i}/{len(manquants)}")

    doublons = con.execute("SELECT count(*) - count(DISTINCT (match_id, num_action)) FROM a").fetchall()[0][0]

    n = ecrire(
        con,
        f"""
        WITH u AS (
            SELECT DISTINCT ON (match_id, num_action) * FROM a ORDER BY match_id, num_action, ordre_source
        ),
        o AS (
            SELECT *, row_number() OVER (PARTITION BY match_id
                      ORDER BY quart_temps, secondes_restantes DESC, ordre_source, num_action) AS ordre
            FROM u
        ),
        s AS (
            SELECT *,
                coalesce(last_value(score_dom IGNORE NULLS) OVER w, 0) AS dom,
                coalesce(last_value(score_ext IGNORE NULLS) OVER w, 0) AS ext,
                last_value(CASE WHEN type IN ('tir', 'lancer franc') AND NOT reussi THEN equipe_id END
                           IGNORE NULLS) OVER (PARTITION BY match_id ORDER BY ordre
                           ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS equipe_echec
            FROM o WINDOW w AS (PARTITION BY match_id ORDER BY ordre)
        )
        SELECT s.match_id, s.num_action, s.ordre, '{saison}' AS saison, m.phase,
               s.quart_temps, s.secondes_restantes, s.type,
               CASE WHEN s.type = 'rebond' AND s.sous_type IS NULL THEN
                    CASE WHEN s.equipe_id = s.equipe_echec THEN 'offensif'
                         WHEN s.equipe_echec IS NOT NULL THEN 'defensif' END
                    ELSE s.sous_type END AS sous_type,
               s.equipe_id, s.joueur1_id, s.joueur2_id, s.joueur3_id, s.reussi, s.points,
               s.dom AS score_dom, s.ext AS score_ext, s.description, s.source
        FROM s LEFT JOIN m USING (match_id)
        ORDER BY s.match_id, s.ordre
        """,
        "actions",
        annee,
    )
    sans = con.execute(
        "SELECT count(*) FROM m WHERE match_id NOT IN (SELECT DISTINCT match_id FROM a)"
    ).fetchall()[0][0]
    return {"actions": n, "doublons_retires": doublons, "matchs_sans_actions": sans, "noms_inconnus": inconnus}
