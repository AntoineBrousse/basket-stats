"""Prépare les données des jeux quotidiens : « Le Profil » (src/data/jeu.json)
et « Le Portrait » (src/data/portrait.json).

Un profil = un joueur et une saison de saison régulière, entre 1997-98 et la dernière
saison complète. Pour rester devinable, le joueur doit avoir joué au moins 50 matchs,
au moins 25 minutes par match, avec des statistiques complètes et au moins 300 tirs
tentés (pour le profil de tir).

Le Portrait = un joueur du même pool, avec poste, taille, pays, université, draft,
première et dernière saisons en saison régulière, âge au 1er février de la dernière
saison, maillot et équipes de cette dernière saison.

Tous ces joueurs peuvent être proposés, et tirés en entraînement. Le défi du jour, lui, ne
retient que des joueurs connus (voir `_connus`).

Le calendrier de chaque jeu (`programme`) est planifié un an à l'avance et enregistré dans
son JSON. Une régénération garde les jours déjà planifiés et complète la suite.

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

# Joueurs connus, pour le défi du jour. Un joueur l'est s'il a fait trois saisons à 15 points de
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

JOURS_PLANIFIES = 365  # le calendrier a toujours au moins un an d'avance
ECART_JOUEUR = 60  # jours minimum entre deux profils du même joueur


def _jour() -> int:
    """Numéro du jour à Paris (1 = DATE_DEBUT), comme `jourDuJeu` dans `profil.ts`."""
    aujourd_hui = datetime.now(ZoneInfo("Europe/Paris")).date()
    return max(0, (aujourd_hui - date.fromisoformat(DATE_DEBUT)).days) + 1


def _planifier(ancien: list, possibles: list, graine: str, joueur=lambda cle: cle, autre_jeu=()) -> list:
    """Garde les réponses déjà planifiées et complète le calendrier jusqu'à un an d'avance.

    Une réponse ne revient qu'une fois toutes les autres passées. L'ordre est mélangé par une
    empreinte : la même entrée donne toujours le même calendrier. `autre_jeu` liste les joueurs
    de l'autre jeu, jour par jour : le même joueur ne tombe pas dans les deux la même semaine.
    """
    programme = list(ancien)
    passages = Counter(programme)

    def rang(cle):
        return passages[cle], hashlib.sha256(f"{graine}:{passages[cle]}:{cle}".encode()).hexdigest()

    while len(programme) < _jour() + JOURS_PLANIFIES:
        n = len(programme)
        exclus = {joueur(cle) for cle in programme[-ECART_JOUEUR:]} | set(autre_jeu[max(0, n - 6) : n + 7])
        choix = min((cle for cle in possibles if joueur(cle) not in exclus), key=rang)
        programme.append(choix)
        passages[choix] += 1
    return programme


def _connus(con, joueurs: dict[int, list], profils: list[list]) -> set[int]:
    """Les joueurs retenus pour le défi du jour."""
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
            joueurs[joueur_id] = [
                int(joueur_id), nom, poste, int(taille_cm), taille_pieds, pays, universite,
                draft, premiere_saison, carriere.get(joueur_id, []),
            ]

    # Données du Portrait : attributs du joueur, première et dernière saisons régulières
    # achevées, âge pendant cette dernière saison et équipes représentées.
    ids = sorted(joueurs)
    marques = ",".join("?" for _ in ids)
    derniers = con.execute(
        f"""
        WITH saisons AS (
            SELECT joueur_id, min(saison) AS premiere_saison, max(saison) AS derniere_saison
            FROM stats_saison
            WHERE phase = 'saison' AND saison <= ? AND joueur_id IN ({marques})
            GROUP BY 1
        )
        SELECT j.joueur_id, j.date_naissance, j.maillot,
               saisons.premiere_saison, saisons.derniere_saison, s.equipes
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
    con.close()

    # Le défi du jour prend les saisons marquantes du joueur (15 points ou plus), ou toutes s'il n'en a pas.
    def cle(p):
        return f"{p[0]}:{p[1]}"

    marquantes = [p for p in profils if p[0] in connus and p[5] >= POINTS_VEDETTE]
    avec_marquantes = {p[0] for p in marquantes}
    possibles = marquantes + [p for p in profils if p[0] in connus - avec_marquantes]

    ancien = json.loads(SORTIE.read_text()) if SORTIE.exists() else {}
    deja = [cle(ancien["profils"][i]) for i in ancien.get("programme", [])]
    if replanifier:
        deja = deja[: _jour()]
    index_profil = {cle(p): i for i, p in enumerate(profils)}
    assert all(c in index_profil for c in deja), "une réponse déjà planifiée manque dans la base"
    programme = _planifier(
        deja, [cle(p) for p in possibles], "extrapass-calendrier-profil-v2", lambda c: int(c.split(":")[0])
    )

    liste_joueurs = sorted(joueurs.values(), key=lambda j: normaliser(j[1]))

    # Contrôles avant d'écrire.
    assert len({cle(p) for p in profils}) == len(profils), "profil en double"
    assert all(p[9] + p[10] + p[11] == 100 for p in profils), "profil de tir qui ne fait pas 100 %"
    assert all(p[0] in joueurs for p in profils), "profil sans joueur"
    assert len({j[1] for j in liste_joueurs}) == len(liste_joueurs), "noms de joueurs en double"
    assert len({cle_recherche(j[1]) for j in liste_joueurs}) == len(liste_joueurs), "noms confondus par la recherche"

    texte = "{\n"
    texte += f' "source": {json.dumps(f"Base NBA locale (box scores officiels NBA.com). Saison régulière {PREMIERE_SAISON} à {DERNIERE_SAISON}.", ensure_ascii=False)},\n'
    texte += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte += f' "programme": {json.dumps([index_profil[c] for c in programme], separators=(",", ":"))},\n'
    texte += ' "joueurs": [\n' + ",\n".join("  " + json.dumps(j, ensure_ascii=False, separators=(",", ":")) for j in liste_joueurs) + "\n ],\n"
    texte += ' "profils": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in profils) + "\n ]\n"
    texte += "}\n"
    SORTIE.write_text(texte)
    print(f"jeu : {len(profils)} profils, dont {len(possibles)} pour le défi du jour, {len(liste_joueurs)} joueurs, dont {len(connus)} connus, {SORTIE.stat().st_size / 1024:.0f} Ko -> {SORTIE.relative_to(RACINE)}")

    # --- Le Portrait : un joueur du pool, sa dernière saison régulière et ses attributs ---
    portraits: list[list] = []
    exclus_sans_naissance = 0
    exclus_sans_saison = 0
    for joueur_id, naissance, maillot, premiere_saison, derniere_saison, equipes in derniers:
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
        ])

    # Par ordre alphabétique : l'ordre du fichier ne doit rien dire du calendrier.
    portraits.sort(key=lambda p: normaliser(p[1]))
    par_id = {p[0]: p for p in portraits}
    ancien_portrait = json.loads(PORTRAIT.read_text()) if PORTRAIT.exists() else {}
    deja_portrait = ancien_portrait.get("programme", [])
    if replanifier:
        deja_portrait = deja_portrait[: _jour()]
    assert all(i in par_id for i in deja_portrait), "un joueur déjà planifié manque dans la base"
    programme_portrait = _planifier(
        deja_portrait, [i for i in par_id if i in connus], "extrapass-calendrier-portrait-v2",
        autre_jeu=[int(c.split(":")[0]) for c in programme],
    )

    assert len({p[0] for p in portraits}) == len(portraits), "portrait en double"
    assert set(p[0] for p in portraits) <= set(joueurs), "portrait sans joueur"
    assert len({cle_recherche(p[1]) for p in portraits}) == len(portraits), "noms confondus par la recherche"
    assert all(18 <= p[10] <= 55 for p in portraits), "âge invraisemblable"
    assert all(p[9] <= DERNIERE_SAISON for p in portraits), "saison actuelle incluse dans le Portrait"
    assert all(p[12] and p[13] for p in portraits), "portrait sans équipe"

    texte_portrait = "{\n"
    texte_portrait += f' "source": {json.dumps("Base NBA locale (box scores et référentiels NBA.com). Saisons régulières jusqu’à " + DERNIERE_SAISON + ".", ensure_ascii=False)},\n'
    texte_portrait += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte_portrait += f' "programme": {json.dumps(programme_portrait, ensure_ascii=False, separators=(",", ":"))},\n'
    texte_portrait += ' "joueurs": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in portraits) + "\n ]\n"
    texte_portrait += "}\n"
    PORTRAIT.write_text(texte_portrait)
    print(
        f"portrait : {len(portraits)} joueurs, {PORTRAIT.stat().st_size / 1024:.0f} Ko"
        f" (sans naissance : {exclus_sans_naissance}, sans saison/équipe : {exclus_sans_saison})"
        f" -> {PORTRAIT.relative_to(RACINE)}"
    )
