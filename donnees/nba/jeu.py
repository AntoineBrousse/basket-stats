"""Prépare les données des jeux quotidiens : « Le Profil » (src/data/jeu.json)
et « Le Portrait » (src/data/portrait.json).

Un profil = un joueur et une saison de saison régulière, entre 1997-98 et la dernière
saison complète. Pour rester devinable, le joueur doit avoir joué au moins 50 matchs,
au moins 25 minutes par match, avec des statistiques complètes et au moins 300 tirs
tentés (pour le profil de tir).

Le Portrait = un joueur du même pool, avec poste, taille, pays, université, draft,
première et dernière saisons en saison régulière, âge au 1er février de la dernière
saison, maillot et équipes de cette dernière saison.

L'ordre des profils et des portraits est celui du jeu : ne jamais le réordonner une fois
publié, sinon les jours déjà joués changent de réponse. Si le fichier existe, les entrées
déjà présentes gardent leur place et les nouvelles sont ajoutées à la fin.

Depuis le dossier donnees/ :

    uv run python -m nba jeu
"""

import hashlib
import json
import unicodedata
from pathlib import Path

from .config import DUCKDB, RACINE

SORTIE = RACINE / "src/data/jeu.json"
PORTRAIT = RACINE / "src/data/portrait.json"
DATE_DEBUT = "2026-12-21"  # jour n° 1 (heure de Paris)
DERNIERE_SAISON = "2025-26"  # dernière saison régulière complète
PREMIERE_SAISON = "1997-98"  # début des données de tirs
MIN_MATCHS = 50
MIN_MINUTES = 25
MIN_TIRS = 300
GRAINE = "extrapass-profil-v1"
GRAINE_PORTRAIT = "extrapass-portrait-v1"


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


def construire():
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
    con.close()

    # Ordre stable : les profils déjà publiés restent en place, les nouveaux arrivent à la fin,
    # mélangés une fois pour toutes par une empreinte déterministe.
    anciens: list[str] = []
    if SORTIE.exists():
        ancien = json.loads(SORTIE.read_text())
        anciens = [f"{p[0]}:{p[1]}" for p in ancien.get("profils", [])]

    cle = lambda p: f"{p[0]}:{p[1]}"
    par_cle = {cle(p): p for p in profils}
    nouveaux = sorted(profils, key=lambda p: hashlib.sha256(f"{GRAINE}:{cle(p)}".encode()).hexdigest())
    ordre = [c for c in anciens if c in par_cle]
    vus = set(ordre)
    ordre += [cle(p) for p in nouveaux if cle(p) not in vus]
    profils = [par_cle[c] for c in ordre]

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
    texte += ' "joueurs": [\n' + ",\n".join("  " + json.dumps(j, ensure_ascii=False, separators=(",", ":")) for j in liste_joueurs) + "\n ],\n"
    texte += ' "profils": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in profils) + "\n ]\n"
    texte += "}\n"
    SORTIE.write_text(texte)
    print(f"jeu : {len(profils)} profils, {len(liste_joueurs)} joueurs, {SORTIE.stat().st_size / 1024:.0f} Ko -> {SORTIE.relative_to(RACINE)}")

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

    anciens_portraits: list[int] = []
    if PORTRAIT.exists():
        ancien_portrait = json.loads(PORTRAIT.read_text())
        anciens_portraits = [p[0] for p in ancien_portrait.get("joueurs", [])]
    par_id = {p[0]: p for p in portraits}
    ordre_portraits = [i for i in anciens_portraits if i in par_id]
    vus_portraits = set(ordre_portraits)
    nouveaux_portraits = [p for p in portraits if p[0] not in vus_portraits]
    nouveaux_portraits.sort(
        key=lambda p: hashlib.sha256(f"{GRAINE_PORTRAIT}:{p[0]}".encode()).hexdigest()
    )
    ordre_portraits += [p[0] for p in nouveaux_portraits]
    portraits = [par_id[i] for i in ordre_portraits]

    assert len({p[0] for p in portraits}) == len(portraits), "portrait en double"
    assert set(p[0] for p in portraits) <= set(joueurs), "portrait sans joueur"
    assert len({cle_recherche(p[1]) for p in portraits}) == len(portraits), "noms confondus par la recherche"
    assert all(18 <= p[10] <= 55 for p in portraits), "âge invraisemblable"
    assert all(p[9] <= DERNIERE_SAISON for p in portraits), "saison actuelle incluse dans le Portrait"
    assert all(p[12] and p[13] for p in portraits), "portrait sans équipe"

    texte_portrait = "{\n"
    texte_portrait += f' "source": {json.dumps("Base NBA locale (box scores et référentiels NBA.com). Saisons régulières jusqu’à " + DERNIERE_SAISON + ".", ensure_ascii=False)},\n'
    texte_portrait += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte_portrait += ' "joueurs": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in portraits) + "\n ]\n"
    texte_portrait += "}\n"
    PORTRAIT.write_text(texte_portrait)
    print(
        f"portrait : {len(portraits)} joueurs, {PORTRAIT.stat().st_size / 1024:.0f} Ko"
        f" (sans naissance : {exclus_sans_naissance}, sans saison/équipe : {exclus_sans_saison})"
        f" -> {PORTRAIT.relative_to(RACINE)}"
    )
