"""Prépare les données du jeu quotidien « Le Profil » (src/data/jeu.json).

Un profil = un joueur et une saison de saison régulière, entre 1997-98 et la dernière
saison complète. Pour rester devinable, le joueur doit avoir joué au moins 50 matchs,
au moins 25 minutes par match, avec des statistiques complètes et au moins 300 tirs
tentés (pour le profil de tir).

L'ordre des profils est celui du jeu : ne jamais le réordonner une fois publié, sinon
les jours déjà joués changent de réponse. Si le fichier existe, les profils déjà
présents gardent leur place et les nouveaux sont ajoutés à la fin.

Depuis le dossier donnees/ :

    uv run python -m nba jeu
"""

import hashlib
import json
import unicodedata
from pathlib import Path

from .config import DUCKDB, RACINE

SORTIE = RACINE / "src/data/jeu.json"
DATE_DEBUT = "2026-12-21"  # jour n° 1 (heure de Paris)
DERNIERE_SAISON = "2025-26"  # dernière saison régulière complète
PREMIERE_SAISON = "1997-98"  # début des données de tirs
MIN_MATCHS = 50
MIN_MINUTES = 25
MIN_TIRS = 300
GRAINE = "extrapass-profil-v1"


def normaliser(texte: str) -> str:
    """Clé de tri insensible aux accents (même principe que la recherche du site)."""
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in texte.lower()).split())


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
    con.close()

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

    texte = "{\n"
    texte += f' "source": {json.dumps(f"Base NBA locale (box scores officiels NBA.com). Saison régulière {PREMIERE_SAISON} à {DERNIERE_SAISON}.", ensure_ascii=False)},\n'
    texte += f' "date_debut": {json.dumps(DATE_DEBUT)},\n'
    texte += ' "joueurs": [\n' + ",\n".join("  " + json.dumps(j, ensure_ascii=False, separators=(",", ":")) for j in liste_joueurs) + "\n ],\n"
    texte += ' "profils": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in profils) + "\n ]\n"
    texte += "}\n"
    SORTIE.write_text(texte)
    print(f"jeu : {len(profils)} profils, {len(liste_joueurs)} joueurs, {SORTIE.stat().st_size / 1024:.0f} Ko -> {SORTIE.relative_to(RACINE)}")
