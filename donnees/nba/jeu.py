"""Prépare les données des jeux quotidiens : « Le Profil » (src/data/jeu.json)
et « Le Portrait » (src/data/portrait.json).

Un profil = un joueur et une saison de saison régulière, entre 1997-98 et la dernière
saison complète. Pour rester devinable, le joueur doit avoir joué au moins 50 matchs,
au moins 25 minutes par match, avec des statistiques complètes et au moins 300 tirs
tentés (pour le profil de tir).

Le Portrait = un joueur du même pool, avec poste, taille, pays, université, draft,
première et dernière saisons en saison régulière, âge au 1er février de la dernière
saison, maillot et équipes de cette dernière saison, plus ses matchs, points, rebonds et passes
par match en carrière pour l'écran de fin.

Tous les joueurs vus en saison régulière depuis 1997-98 peuvent être proposés, même ceux qui ne
sont jamais la réponse (voir `_autres`). La réponse dépend de deux choix du joueur : le groupe
(tous, en activité, anciens : voir `_groupes`) et le niveau (rookie, confirmé, vétéran, du plus
connu au moins connu : voir `_niveaux`).

Chaque combinaison a son calendrier (`programmes[groupe][niveau]`), planifié un an à l'avance et
enregistré dans le JSON du jeu. Une régénération garde les jours déjà planifiés et complète la suite.

Depuis le dossier donnees/ :

    uv run python -m nba jeu                  # met à jour les données, garde le calendrier
    uv run python -m nba jeu --replanifier    # refait aussi le calendrier, à partir de demain
"""

import hashlib
import json
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import DUCKDB, RACINE

SORTIE = RACINE / "src/data/jeu.json"
PORTRAIT = RACINE / "src/data/portrait.json"
DATE_DEBUT = "2026-12-21"  # jour n° 1 (heure de Paris)
DERNIERE_SAISON = "2025-26"  # dernière saison régulière complète
PREMIERE_SAISON = "1997-98"  # début des données de tirs
MIN_MATCHS = 50
MIN_MINUTES = 25
MIN_TIRS = 300

# NBA.com écrit la République démocratique du Congo de trois façons (« Congo » : Christian Eyenga, né à
# Kinshasa). Un seul nom, sinon Le Portrait en fait des pays différents.
MEME_PAYS = {"Congo": "DRC", "Democratic Republic of the Congo": "DRC"}
# Pareil pour les universités et les clubs. Relu joueur par joueur : Miami et « Miami (Ohio) », ou « St. Mary's (CA) »
# et « St. Mary's (TX) », sont bien différents. À compléter si NBA.com invente une nouvelle écriture.
MEME_UNIVERSITE = {
    "Barcelona, Spain": "FC Barcelona", "Brisbane Bullets (Australia)": "Brisbane", "CB Gran Canaria": "Gran Canaria",
    "Cal State-Long Beach": "Long Beach State", "California State-Fullerton": "Cal State-Fullerton",
    "California-Santa Barbara": "Cal-Santa Barbara", "Charleston": "College of Charleston", "Detroit": "Detroit Mercy",
    "Efes Pilsen": "Anadolu Efes", "Elan Bearnais": "Pau Orthez", "G League Ignite": "NBA G League Ignite",
    "Illinois-Urbana-Champaign": "Illinois", "Le Mans Sarthe": "Le Mans", "Louisana-Lafayette": "Louisiana-Lafayette",
    "Loyola (IL)": "Loyola-Chicago", "Memphis State": "Memphis", "Nevada-Reno": "Nevada",
    "Ratiopharm Ulm (Germany)": "Ratiopharm Ulm", "Saint Mary's": "St. Mary's (CA)", "St. John's": "St. John's (NY)",
    "St. John's, N.Y.": "St. John's (NY)", "St. Mary's": "St. Mary's (CA)", "St. Mary's College": "St. Mary's (CA)",
    "Sydney": "Sydney Kings", "Tau Ceramica": "Baskonia", "Texas Christian": "TCU", "UCONN": "Connecticut",
    "USC": "Southern California", "University of California, Berkeley": "California",
    "University of Colorado Boulder": "Colorado", "University of Dayton": "Dayton",
    "University of Nebraska-Lincoln": "Nebraska", "University of Texas at Austin": "Texas",
    "Va Commonwealth": "Virginia Commonwealth", "Valencia, Spain": "Valencia", "Wisc.-Green Bay": "Wisconsin-Green Bay",
}

# Corrections à des données biographiques erronées ou ambiguës de NBA.com.
CORRECTIONS_JOUEURS = {
    1642259: {"universite": "Perth Wildcats"},
    201586: {"pays": "Congo"},
}


def corriger(joueur_id: int, pays: str | None, universite: str | None) -> tuple[str | None, str | None]:
    correction = CORRECTIONS_JOUEURS.get(joueur_id, {})
    return correction.get("pays", MEME_PAYS.get(pays, pays)), correction.get(
        "universite", MEME_UNIVERSITE.get(universite, universite)
    )

# Joueurs connus (niveaux rookie et confirmé). Un joueur l'est s'il a fait trois saisons à 15 points de
# moyenne (une seule suffit s'il joue encore), ou huit saisons de titulaire.
POINTS_VEDETTE = 15
SAISONS_VEDETTE = 3
SAISONS_TITULAIRE = 8
# Connus pour autre chose que leurs points ou leur longévité : liste à compléter à la main.
AUSSI_CONNUS = [
    # Années 1990 et 2000
    "A.C. Green", "Andrew Bynum", "Anthony Mason", "Arvydas Sabonis", "Brent Barry", "Charles Oakley",
    "Chris Kaman", "Dennis Rodman", "Dikembe Mutombo", "Earl Boykins", "Horace Grant", "Kwame Brown",
    "Luke Walton", "Mark Jackson", "Mickael Pietrus", "Muggsy Bogues", "Nate Robinson", "Rafer Alston",
    "Raja Bell", "Rick Fox", "Robert Horry", "Shawn Bradley", "Toni Kukoc", "Vlade Divac",
    # Années 2010
    "Anderson Varejao", "Andrew Bogut", "Danny Green", "Dion Waiters", "Hassan Whiteside", "Ian Mahinmi",
    "Jae Crowder", "JaVale McGee", "Jeremy Lin", "Joakim Noah", "Kendrick Perkins", "Lance Stephenson",
    "Leandro Barbosa", "Mario Chalmers", "Matthew Dellavedova", "Michael Beasley", "Michael Carter-Williams",
    "Montrezl Harrell", "Nick Young", "Patty Mills", "Robin Lopez", "Roy Hibbert", "Shaun Livingston",
    "Thabo Sefolosha", "Tony Allen", "Tristan Thompson", "Udonis Haslem",
    # Encore en activité
    "Alex Caruso", "Ausar Thompson", "Bilal Coulibaly", "Bobby Portis Jr.", "Duncan Robinson", "Dyson Daniels",
    "Guerschon Yabusele", "Herbert Jones", "Isaiah Hartenstein", "Jaden McDaniels", "Jakob Poeltl", "Jalen Suggs",
    "Joe Ingles", "Josh Hart", "Kelly Olynyk", "Lonzo Ball", "Markelle Fultz", "Naz Reid", "Nic Claxton",
    "Rui Hachimura", "Scoot Henderson", "T.J. McConnell", "Walker Kessler",
]

# Parmi les joueurs connus, les stars font le niveau rookie : une note de notoriété assez haute (voir
# `_notoriete`), plus facile à atteindre pour un joueur vu lors de la dernière saison complète.
NOTE_STAR = 90
NOTE_STAR_RECENTE = 40
# Des stars que leurs statistiques ne suffisent pas à repérer : liste à compléter à la main.
AUSSI_STARS = [
    "Andre Iguodala", "Anfernee Hardaway", "Ben Wallace", "Chauncey Billups", "Chet Holmgren", "Cooper Flagg",
    "Dennis Rodman", "Derek Fisher", "Derrick Rose", "Dikembe Mutombo", "Isaiah Thomas", "Jalen Williams",
    "Jamal Crawford", "Jason Terry", "Jason Williams", "Jermaine O'Neal", "Joakim Noah", "JR Smith",
    "Lamar Odom", "Manu Ginobili", "Marc Gasol", "Metta World Peace", "Peja Stojakovic", "Rajon Rondo",
    "Rasheed Wallace", "Richard Hamilton", "Robert Horry", "Toni Kukoc", "Tyson Chandler", "Yao Ming",
]

JOURS_PLANIFIES = 365  # le calendrier a toujours au moins un an d'avance
ECART_JOUEUR = 60  # jours minimum entre deux profils du même joueur


def _jour() -> int:
    """Numéro du jour à Paris (1 = DATE_DEBUT), comme `jourDuJeu` dans `profil.ts`."""
    aujourd_hui = datetime.now(ZoneInfo("Europe/Paris")).date()
    return max(0, (aujourd_hui - date.fromisoformat(DATE_DEBUT)).days) + 1


def _planifier(ancien: list, possibles: list, graine: str, joueur=lambda cle: cle, autres=()) -> list:
    """Garde les réponses déjà planifiées et complète le calendrier jusqu'à un an d'avance.

    Une réponse ne revient qu'une fois toutes les autres passées. L'ordre est mélangé par une
    empreinte : la même entrée donne toujours le même calendrier. `autres` donne les joueurs des
    autres calendriers, jour par jour : le même joueur ne tombe pas dans deux défis la même semaine.
    """
    programme = list(ancien)
    passages = Counter(programme)

    def rang(cle):
        return passages[cle], hashlib.sha256(f"{graine}:{passages[cle]}:{cle}".encode()).hexdigest()

    while len(programme) < _jour() + JOURS_PLANIFIES:
        n = len(programme)
        voisins = {i for autre in autres for i in autre[max(0, n - 6) : n + 7]}
        exclus = {joueur(cle) for cle in programme[-ECART_JOUEUR:]} | voisins
        choix = min((cle for cle in possibles if joueur(cle) not in exclus), key=rang)
        programme.append(choix)
        passages[choix] += 1
    return programme


def _connus(con, joueurs: dict[int, list], profils: list[list]) -> set[int]:
    """Les joueurs des niveaux rookie et confirmé."""
    titularisations = Counter(p[0] for p in profils)
    par_nom = {j[1]: j[0] for j in joueurs.values()}
    absents = [nom for nom in AUSSI_CONNUS if nom not in par_nom]
    assert not absents, f"AUSSI_CONNUS : noms absents du jeu : {absents}"
    connus = {par_nom[nom] for nom in AUSSI_CONNUS}
    for joueur_id, vedette, derniere in con.execute(
        """
        SELECT joueur_id, count(*) FILTER (matchs >= ? AND points_par_match >= ?), max(saison)
        FROM stats_saison WHERE phase = 'saison' AND saison <= ? GROUP BY 1
        """,
        [MIN_MATCHS, POINTS_VEDETTE, DERNIERE_SAISON],
    ).fetchall():
        if joueur_id in joueurs and (
            vedette >= SAISONS_VEDETTE
            or (vedette >= 1 and derniere == DERNIERE_SAISON)
            or titularisations[joueur_id] >= SAISONS_TITULAIRE
        ):
            connus.add(joueur_id)
    return connus


def _groupes(con, joueurs: set[int]) -> dict[str, set[int]]:
    """Joueurs en activité (vus en NBA depuis le début de la saison la plus récente de la base) et
    anciens (plus vus depuis la saison d'avant DERNIERE_SAISON). Les autres, blessés, sans club ou tout
    juste retraités, ne sont dans aucun groupe : la base ne permet pas de trancher."""
    derniere = dict(con.execute("SELECT joueur_id, derniere_saison FROM joueurs").fetchall())
    recente = max(derniere.values())
    return {
        "actifs": {i for i in joueurs if derniere[i] == recente},
        "anciens": {i for i in joueurs if derniere[i] < DERNIERE_SAISON},
    }


def _autres(con, reponses: dict[int, list], nom_equipe) -> list[list]:
    """Les joueurs qu'on peut proposer mais qui ne sont jamais la réponse : tous les autres joueurs vus en
    saison régulière depuis PREMIERE_SAISON, au format du Portrait, sans les chiffres de carrière.

    Une donnée absente de la base vaut None. Un débutant n'a pas encore de dernière saison complète : elle
    vaut None aussi, et son âge et son équipe sont ceux de la saison en cours."""
    autres = []
    for (
        joueur_id, nom, poste, taille_cm, taille_pieds, pays, universite, draft_annee, draft_tour, draft_rang,
        naissance, maillot, premiere_saison, derniere_saison, saison, equipes,
    ) in con.execute(
        """
        WITH saisons AS (
            SELECT joueur_id, min(saison) AS premiere, max(saison) FILTER (saison <= ?) AS derniere,
                   coalesce(max(saison) FILTER (saison <= ?), max(saison)) AS saison
            FROM stats_saison WHERE phase = 'saison' GROUP BY 1 HAVING max(saison) >= ?
        )
        SELECT j.joueur_id, j.nom, nullif(trim(j.poste), ''), j.taille_cm, nullif(trim(j.taille_pieds), ''),
               j.pays, nullif(trim(j.universite, ' -'), ''), j.draft_annee, j.draft_tour, j.draft_rang,
               j.date_naissance, nullif(trim(j.maillot), ''), saisons.premiere, saisons.derniere, s.saison, s.equipes
        FROM saisons
        JOIN joueurs j USING (joueur_id)
        JOIN stats_saison s ON s.joueur_id = j.joueur_id AND s.saison = saisons.saison AND s.phase = 'saison'
        """,
        [DERNIERE_SAISON, DERNIERE_SAISON, PREMIERE_SAISON],
    ).fetchall():
        if joueur_id in reponses:
            continue
        sigles = equipes.split("/")
        pays_corrige, universite_corrigee = corriger(joueur_id, pays, universite)
        autres.append([
            joueur_id, nom, poste, taille_cm, taille_pieds, pays_corrige,
            universite_corrigee,
            [draft_annee, draft_tour, draft_rang] if draft_annee is not None else None,
            premiere_saison, derniere_saison, age_au_premier_fevrier(naissance, saison), maillot,
            sigles, [nom_equipe(s, saison) for s in sigles],
        ])

    # Dix noms sont portés par deux joueurs : on ajoute une équipe et la saison. Une réponse garde son nom
    # tel quel, « Patrick Ewing » reste le père.
    noms = Counter(cle_recherche(j[1]) for j in [*reponses.values(), *autres])
    for a in autres:
        if noms[cle_recherche(a[1])] > 1:
            a[1] += f" ({a[12][0]} {a[9] or a[8]})"
    return sorted(autres, key=lambda a: normaliser(a[1]))


def _notoriete(con) -> dict[int, float]:
    """Une note par joueur : ses saisons au-dessus de 20 en points + passes + 0,7 × rebonds par match,
    son volume en playoffs, et un bonus pour sa meilleure saison."""
    return dict(con.execute(
        """
        WITH s AS (
            SELECT joueur_id, phase, matchs,
                   points_par_match + 0.7 * coalesce(rebonds_par_match, 0) + coalesce(passes_par_match, 0) AS total
            FROM stats_saison WHERE saison <= ? AND phase IN ('saison', 'playoffs')
        )
        SELECT joueur_id,
               coalesce(sum(greatest(0, total - 20)) FILTER (phase = 'saison' AND matchs >= 40), 0)
               + coalesce(sum(matchs * greatest(0, total - 10)) FILTER (phase = 'playoffs'), 0) / 100
               + 2 * greatest(0, coalesce(max(total) FILTER (phase = 'saison' AND matchs >= 40), 0) - 25)
        FROM s GROUP BY 1
        """,
        [DERNIERE_SAISON],
    ).fetchall())


def _niveaux(con, joueurs: dict[int, list], connus: set[int]) -> dict[str, set[int]]:
    """Trois niveaux sans joueur en commun : les stars, les autres joueurs connus, puis le reste."""
    par_nom = {joueurs[i][1]: i for i in connus}
    absents = [nom for nom in AUSSI_STARS if nom not in par_nom]
    assert not absents, f"AUSSI_STARS : noms absents des joueurs connus : {absents}"
    derniere = dict(con.execute("SELECT joueur_id, derniere_saison FROM joueurs").fetchall())
    note = _notoriete(con)
    stars = {par_nom[nom] for nom in AUSSI_STARS} | {
        i for i in connus if note[i] >= (NOTE_STAR_RECENTE if derniere[i] >= DERNIERE_SAISON else NOTE_STAR)
    }
    return {"rookie": stars, "confirme": connus - stars, "veteran": set(joueurs) - connus}


def _calendriers(ancien: dict, possibles: dict, joueur, replanifier: bool, jeu: str, autre_jeu: dict) -> dict:
    """Les calendriers d'un jeu, par groupe et par niveau. `possibles` et `ancien` ont la même forme.

    Un même joueur ne tombe pas dans deux calendriers à moins d'une semaine d'écart, les deux jeux compris.
    """
    calendriers = {}
    for choix, reponses in possibles.items():
        planifies = ancien.get(choix, [])
        permis = set(reponses)
        # Un jour à venir dont le joueur a changé de groupe ou de niveau est replanifié, avec la suite.
        n = next((n for n, c in enumerate(planifies) if n >= _jour() and c not in permis), len(planifies))
        ancien = ancien | {choix: planifies[: _jour() if replanifier else n]}
    for choix, reponses in possibles.items():
        autres = [[joueur(c) for c in p] for k, p in (ancien | calendriers).items() if k != choix]
        calendriers[choix] = _planifier(
            ancien[choix], reponses, f"extrapass-calendrier-{jeu}-{'-'.join(choix)}-v3", joueur,
            autres=autres + list(autre_jeu.values()),
        )
    return calendriers


def _lire(ancien: dict, reponse=lambda c: c) -> dict:
    return {
        (groupe, niveau): [reponse(c) for c in jours]
        for groupe, niveaux in ancien.get("programmes", {}).items() for niveau, jours in niveaux.items()
    }


def _ecrire(calendriers: dict, groupes: dict, niveaux: dict, reponse=lambda c: c) -> str:
    """Les groupes, les niveaux et les calendriers, en JSON (le niveau vétéran est tout le reste)."""
    programmes: dict = {}
    for (groupe, niveau), jours in calendriers.items():
        programmes.setdefault(groupe, {})[niveau] = [reponse(c) for c in jours]
    lignes = {**{g: sorted(ids) for g, ids in groupes.items()},
              "niveaux": {n: sorted(niveaux[n]) for n in ("rookie", "confirme")}, "programmes": programmes}
    return "".join(f' "{cle}": {json.dumps(v, separators=(",", ":"))},\n' for cle, v in lignes.items())


def _lignes(cle: str, elements: list[list]) -> str:
    """Une liste du JSON, un élément par ligne."""
    return f' "{cle}": [\n' + ",\n".join("  " + json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in elements) + "\n ]"


def age_au_premier_fevrier(naissance, saison: str) -> int:
    """Âge du joueur au 1er février de l'année où se termine la saison (convention NBA)."""
    annee = int(saison[:4]) + 1
    return annee - naissance.year - (1 if (naissance.month, naissance.day) > (2, 1) else 0)


def normaliser(texte: str) -> str:
    """Clé de tri insensible aux accents."""
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in texte.lower()).split())


def cle_recherche(texte: str) -> str:
    """Normalisation identique à la recherche de noms dans `profil.ts`."""
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    texte = texte.replace(".", "").replace("'", "").replace("’", "")
    return " ".join("".join(c if c.isalnum() else " " for c in texte).split())


def _noms_equipes(periodes: list[tuple[str, str, int, int]]):
    par_sigle: dict[str, list[tuple[int, int, str]]] = {}
    for sigle, nom, debut, fin in periodes:
        par_sigle.setdefault(sigle, []).append((debut, fin, nom))

    def nom(sigle: str, saison: str) -> str:
        annee = int(saison[:4])
        for debut, fin, nom_complet in par_sigle.get(sigle, []):
            if debut <= annee <= fin:
                return nom_complet
        return sigle

    return nom


def construire(replanifier: bool = False):
    import duckdb

    con = duckdb.connect(str(DUCKDB), read_only=True)
    con.execute("SET preserve_insertion_order = false").fetchall()

    periodes = con.execute("SELECT sigle, nom_complet, annee_debut, annee_fin FROM equipes").fetchall()
    nom_equipe = _noms_equipes(periodes)

    carriere: dict[int, list[str]] = {}
    for joueur_id, sigle in con.execute(
        "SELECT joueur_id, sigle FROM parcours WHERE premiere_saison <= ? ORDER BY joueur_id, etape, premiere_saison",
        [DERNIERE_SAISON],
    ).fetchall():
        equipes = carriere.setdefault(joueur_id, [])
        if sigle not in equipes:
            equipes.append(sigle)

    lignes = con.execute(
        """
        WITH tirs AS (
          SELECT joueur_id, saison,
            sum(CASE WHEN zone IN ('cercle', 'raquette') THEN tirs ELSE 0 END) AS interieur,
            sum(CASE WHEN zone = 'mi-distance' THEN tirs ELSE 0 END) AS mi_distance,
            sum(CASE WHEN zone IN ('corner 3 gauche', 'corner 3 droit', '3 points axe') THEN tirs ELSE 0 END) AS trois
          FROM tirs_zones
          WHERE phase = 'saison' AND saison BETWEEN ? AND ?
          GROUP BY joueur_id, saison
          HAVING sum(tirs) >= ?
        )
        SELECT s.joueur_id, s.saison, s.equipes, s.matchs,
          round(s.points_par_match, 1), round(s.rebonds_par_match, 1),
          round(s.passes_par_match, 1), round(s.true_shooting, 1),
          t.interieur, t.mi_distance, t.trois,
          j.nom, j.poste, j.taille_cm, j.taille_pieds, j.pays, j.universite,
          j.draft_annee, j.draft_tour, j.draft_rang, j.premiere_saison
        FROM stats_saison s
        JOIN tirs t USING (joueur_id, saison)
        JOIN joueurs j USING (joueur_id)
        WHERE s.phase = 'saison' AND s.saison BETWEEN ? AND ?
          AND s.stats_completes AND s.matchs >= ? AND s.minutes_par_match >= ?
          AND trim(coalesce(j.poste, '')) <> ''
          AND j.taille_cm IS NOT NULL AND trim(coalesce(j.taille_pieds, '')) <> ''
          AND trim(coalesce(j.pays, '')) <> ''
          AND trim(coalesce(j.universite, '')) <> ''
        ORDER BY s.joueur_id, s.saison
        """,
        [PREMIERE_SAISON, DERNIERE_SAISON, MIN_TIRS, PREMIERE_SAISON, DERNIERE_SAISON, MIN_MATCHS, MIN_MINUTES],
    ).fetchall()

    profils: list[list] = []
    joueurs: dict[int, list] = {}

    for (
        joueur_id, saison, equipes, matchs, pts, reb, pd, ts,
        interieur, mi_distance, trois, nom, poste, taille_cm, taille_pieds,
        pays, universite, draft_annee, draft_tour, draft_rang, premiere_saison,
    ) in lignes:
        total = interieur + mi_distance + trois
        if total == 0:
            continue
        interieur_pct = int(round(100 * interieur / total))
        mi_pct = int(round(100 * mi_distance / total))
        trois_pct = max(0, 100 - interieur_pct - mi_pct)
        sigles = equipes.split("/")
        noms = " / ".join(nom_equipe(s, saison) for s in sigles)

        profils.append([
            joueur_id, saison, equipes, noms, int(matchs),
            float(pts), float(reb), float(pd), float(ts),
            interieur_pct, mi_pct, trois_pct,
        ])

        if joueur_id not in joueurs:
            draft = [int(draft_annee), int(draft_tour), int(draft_rang)] if draft_annee is not None else None
            pays_corrige, universite_corrigee = corriger(joueur_id, pays, universite)
            joueurs[joueur_id] = [
                int(joueur_id), nom, poste, int(taille_cm), taille_pieds, pays_corrige,
                universite_corrigee, draft, premiere_saison, carriere.get(joueur_id, []),
            ]

    # Données du Portrait : attributs du joueur, première et dernière saisons régulières
    # achevées, âge pendant cette dernière saison, équipes représentées et chiffres de carrière.
    ids = sorted(joueurs)
    marques = ",".join("?" for _ in ids)
    derniers = con.execute(
        f"""
        WITH saisons AS (
            SELECT joueur_id, min(saison) AS premiere_saison, max(saison) AS derniere_saison,
                   -- × 10 avant l'arrondi : sinon 1,45 devient 1,4, faute de valeur exacte en mémoire
                   sum(matchs) AS matchs, round(10 * sum(points) / sum(matchs)) / 10 AS points,
                   round(10 * sum(rebonds) / sum(matchs)) / 10 AS rebonds,
                   round(10 * sum(passes) / sum(matchs)) / 10 AS passes,
                   bool_and(stats_completes) AS stats_completes
            FROM stats_saison
            WHERE phase = 'saison' AND saison <= ? AND joueur_id IN ({marques})
            GROUP BY 1
        )
        SELECT j.joueur_id, j.date_naissance, j.maillot,
               saisons.premiere_saison, saisons.derniere_saison, s.equipes,
               saisons.matchs, saisons.points, saisons.rebonds, saisons.passes, saisons.stats_completes
        FROM joueurs j
        JOIN saisons USING (joueur_id)
        LEFT JOIN stats_saison s
          ON s.joueur_id = j.joueur_id
         AND s.saison = saisons.derniere_saison
         AND s.phase = 'saison'
        """,
        [DERNIERE_SAISON] + ids,
    ).fetchall()
    connus = _connus(con, joueurs, profils)
    autres = _autres(con, joueurs, nom_equipe)
    groupes = _groupes(con, {*joueurs, *(a[0] for a in autres)})
    niveaux = _niveaux(con, joueurs, connus)
    con.close()

    # La réponse du Profil est une saison marquante du joueur (15 points ou plus), ou n'importe laquelle s'il n'en a pas.
    def cle(p):
        return f"{p[0]}:{p[1]}"

    marquantes = [p for p in profils if p[5] >= POINTS_VEDETTE]
    avec_marquantes = {p[0] for p in marquantes}
    possibles = marquantes + [p for p in profils if p[0] not in avec_marquantes]

    ancien = json.loads(SORTIE.read_text()) if SORTIE.exists() else {}
    index_profil = {cle(p): i for i, p in enumerate(profils)}
    choix = {
        (groupe, niveau): membres & ids
        for niveau, ids in niveaux.items() for groupe, membres in {"tous": set(joueurs), **groupes}.items()
    }
    ancien_profil = _lire(ancien, lambda i: cle(ancien["profils"][i]))
    ancien_portrait = _lire(json.loads(PORTRAIT.read_text()) if PORTRAIT.exists() else {})
    assert all(c in index_profil for p in ancien_profil.values() for c in p), "une réponse déjà planifiée manque dans la base"
    assert all(i in joueurs for p in ancien_portrait.values() for i in p), "un joueur déjà planifié manque dans la base"

    def joueur_de(c: str) -> int:
        return int(c.split(":")[0])

    calendriers_profil = _calendriers(
        ancien_profil, {k: [cle(p) for p in possibles if p[0] in ids] for k, ids in choix.items()},
        joueur_de, replanifier, "profil", {k: p[: _jour()] if replanifier else p for k, p in ancien_portrait.items()},
    )
    calendriers_portrait = _calendriers(
        ancien_portrait, {k: sorted(ids) for k, ids in choix.items()}, lambda i: i, replanifier, "portrait",
        {k: [joueur_de(c) for c in p] for k, p in calendriers_profil.items()},
    )

    liste_joueurs = sorted(joueurs.values(), key=lambda j: normaliser(j[1]))

    # Contrôles avant d'écrire.
    assert len({cle(p) for p in profils}) == len(profils), "profil en double"
    assert all(p[9] + p[10] + p[11] == 100 for p in profils), "profil de tir qui ne fait pas 100 %"
    assert all(p[0] in joueurs for p in profils), "profil sans joueur"
    proposables = [*liste_joueurs, *autres]
    assert len({j[0] for j in proposables}) == len(proposables), "joueur en double"
    assert len({cle_recherche(j[1]) for j in proposables}) == len(proposables), "noms confondus par la recherche"
    assert all(a[5] and a[8] and a[12] and 18 <= a[10] <= 55 for a in autres), "joueur proposable incomplet"

    texte = "{\n"
    texte += f' "source": {json.dumps(f"Base NBA locale (box scores officiels NBA.com). Saison régulière {PREMIERE_SAISON} à {DERNIERE_SAISON}.", ensure_ascii=False)},\n'
    texte += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte += _ecrire(calendriers_profil, groupes, niveaux, index_profil.get)
    texte += _lignes("joueurs", liste_joueurs) + ",\n"
    texte += _lignes("autres", [[a[0], a[1], a[8]] for a in autres]) + ",\n"  # la recherche affiche la première saison
    texte += _lignes("profils", profils) + "\n"
    texte += "}\n"
    SORTIE.write_text(texte)
    print(f"jeu : {len(profils)} profils, dont {len(possibles)} possibles, {len(liste_joueurs)} joueurs, dont {len(connus)} connus, et {len(autres)} autres proposables, {SORTIE.stat().st_size / 1024:.0f} Ko -> {SORTIE.relative_to(RACINE)}")

    print("  " + ", ".join(f"{g} {n} : {len(ids)}" for (g, n), ids in choix.items()))

    # --- Le Portrait : un joueur du pool, sa dernière saison régulière et ses attributs ---
    portraits: list[list] = []
    exclus_sans_naissance = 0
    exclus_sans_saison = 0
    for (
        joueur_id, naissance, maillot, premiere_saison, derniere_saison, equipes,
        matchs, points, rebonds, passes, stats_completes,
    ) in derniers:
        if joueur_id not in joueurs:
            continue
        if naissance is None:
            exclus_sans_naissance += 1
            continue
        if not premiere_saison or not derniere_saison or not equipes:
            exclus_sans_saison += 1
            continue
        _, nom, poste_j, taille_cm_j, taille_pieds_j, pays_j, universite_j, draft_j, _, _ = joueurs[joueur_id]
        sigles = [s for s in (equipes or "").split("/") if s]
        if not sigles:
            exclus_sans_saison += 1
            continue
        noms = [nom_equipe(s, derniere_saison) for s in sigles]
        age = age_au_premier_fevrier(naissance, derniere_saison)
        portraits.append([
            int(joueur_id), nom, poste_j, taille_cm_j, taille_pieds_j, pays_j, universite_j,
            draft_j, premiere_saison, derniere_saison, age,
            maillot.strip() if maillot and maillot.strip() else None, sigles, noms,
            [int(matchs), float(points), float(rebonds), float(passes)],
        ])
        assert stats_completes, f"chiffres de carrière incomplets : {nom}"

    # Par ordre alphabétique : l'ordre du fichier ne doit rien dire du calendrier.
    portraits.sort(key=lambda p: normaliser(p[1]))
    assert {p[0] for p in portraits} >= {i for p in calendriers_portrait.values() for i in p}, "un joueur planifié n'a pas de portrait"
    assert len({p[0] for p in portraits}) == len(portraits), "portrait en double"
    assert set(p[0] for p in portraits) <= set(joueurs), "portrait sans joueur"
    assert len({cle_recherche(p[1]) for p in portraits}) == len(portraits), "noms confondus par la recherche"
    assert all(18 <= p[10] <= 55 for p in portraits), "âge invraisemblable"
    assert all(p[9] <= DERNIERE_SAISON for p in portraits), "saison actuelle incluse dans le Portrait"
    assert all(p[12] and p[13] for p in portraits), "portrait sans équipe"

    texte_portrait = "{\n"
    texte_portrait += f' "source": {json.dumps("Base NBA locale (box scores et référentiels NBA.com). Saisons régulières jusqu’à " + DERNIERE_SAISON + ".", ensure_ascii=False)},\n'
    texte_portrait += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte_portrait += _ecrire(calendriers_portrait, groupes, niveaux)
    texte_portrait += _lignes("joueurs", portraits) + ",\n" + _lignes("autres", autres) + "\n"
    texte_portrait += "}\n"
    PORTRAIT.write_text(texte_portrait)
    print(
        f"portrait : {len(portraits)} joueurs, {PORTRAIT.stat().st_size / 1024:.0f} Ko"
        f" (sans naissance : {exclus_sans_naissance}, sans saison/équipe : {exclus_sans_saison})"
        f" -> {PORTRAIT.relative_to(RACINE)}"
    )
