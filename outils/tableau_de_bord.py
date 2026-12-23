"""Tableau de bord local : pages vues, parties jouées, journal des requêtes, Google Search Console et Bing.

    python3 outils/tableau_de_bord.py               # à partir des données déjà sur le PC
    python3 outils/tableau_de_bord.py --actualiser  # les redemande d'abord à Cloudflare, Google et Bing

Le résultat (rapports-seo/tableau-de-bord.html) reste hors de Git : le dépôt est public.
Aucune dépendance : bibliothèque standard seulement.
"""

import argparse
import collections
import datetime as dt
import html
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parents[1]
RAPPORTS = RACINE / "rapports-seo"
BASE_LOGS = RACINE / "journal/exports/logs.sqlite"
SORTIE = RAPPORTS / "tableau-de-bord.html"
PARIS = ZoneInfo("Europe/Paris")
SITE = "https://extrapass.app"

# Chemins que seul un scanner de failles demande sur un site statique.
PIEGES = re.compile(r"/\.(env|git|aws|ssh|vscode|docker)|\.php|/wp-|/wordpress|phpmyadmin|/cgi-bin|\.sql$|\.bak$", re.I)
# Réseaux d'où ces robots viennent. Les autres robots ne sont pas vérifiables ainsi.
RESEAUX = {
    "Googlebot": {15169},
    "Google-Extended": {15169},
    "Bingbot": {8075},
    "GPTBot": {8075},
    "OAI-SearchBot": {8075},
    "ChatGPT-User": {8075},
    "Applebot": {714},
}
HEBERGEURS = re.compile(
    r"google|amazon|microsoft|ovh|digitalocean|hetzner|hosting|host\b|cloud(?!flare)|data ?cent|server|"
    r"dedicated|techoff|contabo|linode|akamai|alibaba|tencent|oracle|leaseweb|m247|collyer",
    re.I,
)
SERIES = ["Robots d'IA", "Moteurs", "Autres robots", "Visiteurs probables"]
# Valeurs envoyées par src/mesure.ts, dans l'ordre d'affichage.
JEUX = {"profil": "Le Profil", "portrait": "Le Portrait"}
MODES = {"quotidien": "défi du jour", "entrainement": "entraînement"}
GROUPES = {"tous": "Tous", "actifs": "En activité", "anciens": "Anciens"}
NIVEAUX = {"rookie": "Rookie", "confirme": "Confirmé", "veteran": "Vétéran"}


def actualiser():
    """Chaque source est indépendante : si l'une échoue, on garde ses données précédentes."""
    echecs = []
    for nom, commande in (
        ("journal Cloudflare", [str(RACINE / "journal/exporter.sh")]),
        ("Search Console et Bing", [sys.executable, str(RACINE / "outils/seo_automatiser.py")]),
    ):
        print(f"--- Mise à jour : {nom}")
        try:
            ok = subprocess.run(commande, cwd=RACINE, stdin=subprocess.DEVNULL, timeout=600).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        if not ok:
            echecs.append(nom)
    return echecs


def lire_json(nom):
    chemin = RAPPORTS / nom
    if not chemin.is_file():
        return None, None
    return json.loads(chemin.read_text(encoding="utf-8")), dt.datetime.fromtimestamp(chemin.stat().st_mtime, PARIS)


def lire_logs(nom="visites"):
    """Table du dernier export. `evenements` n'existe pas dans les exports d'avant la mesure des parties."""
    if not BASE_LOGS.is_file():
        return []
    base = sqlite3.connect(f"file:{BASE_LOGS}?mode=ro", uri=True)
    base.row_factory = sqlite3.Row
    existe = base.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (nom,)).fetchone()
    lignes = [dict(l) for l in base.execute(f"SELECT * FROM {nom} ORDER BY horodatage")] if existe else []
    base.close()
    for l in lignes:
        l["quand"] = dt.datetime.fromisoformat(l["horodatage"].replace("Z", "+00:00")).astimezone(PARIS)
    return lignes


def classer(lignes):
    """Ajoute à chaque ligne son « acteur » : une des SERIES, « Scanners », « Faux robots » ou « Hébergeurs ».

    Sans adresse IP, une « source » est le couple réseau + user-agent sur une journée.
    """
    sources = collections.defaultdict(list)
    for l in lignes:
        sources[(l["asn"], l["user_agent"], l["quand"].date())].append(l)
    for groupe in sources.values():
        erreurs = sum(l["statut"] == 404 for l in groupe)
        scanner = any(PIEGES.search(l["chemin"]) for l in groupe) or (len(groupe) >= 20 and erreurs > len(groupe) / 2)
        for l in groupe:
            attendu = RESEAUX.get(l["robot"])
            if attendu and l["asn"] not in attendu:
                l["acteur"] = "Faux robots"
            elif scanner:
                l["acteur"] = "Scanners"
            elif l["categorie"] == "ia":
                l["acteur"] = SERIES[0]
            elif l["categorie"] == "moteur":
                l["acteur"] = SERIES[1]
            elif l["categorie"] != "navigateur":
                l["acteur"] = SERIES[2]
            elif HEBERGEURS.search(l["operateur"] or ""):
                l["acteur"] = "Hébergeurs"
            else:
                l["acteur"] = SERIES[3]


def page_lue(l):
    return l["statut"] == 200 and l["chemin"].endswith("/")


def e(valeur):
    return html.escape(str(valeur))


def court(url):
    return url.removeprefix(SITE) or "/"


def jour(d):
    return d.strftime("%d/%m")


def moment(d):
    return d.strftime("%d/%m %H:%M") if d else "–"


def table(entetes, lignes, vide="Rien pour l'instant."):
    """Les colonnes de nombres sont alignées à droite, « 65 % » et « 3,4 » compris."""
    if not lignes:
        return f'<p class="vide">{e(vide)}</p>'
    chiffre = lambda c: isinstance(c, (int, float)) or re.fullmatch(r"[\d,]+( %)?", c or "")
    nombre = [any(chiffre(c) for c in colonne) for colonne in zip(*lignes)]
    classe = lambda i: ' class="n"' if nombre[i] else ""
    tete = "".join(f"<th{classe(i)}>{e(t)}</th>" for i, t in enumerate(entetes))
    corps = "".join(
        "<tr>" + "".join(f"<td{classe(i)}>{e(c)}</td>" for i, c in enumerate(ligne)) + "</tr>" for ligne in lignes
    )
    return f'<div class="defile"><table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>'


def barres(jours, series, noms):
    """Barres empilées par jour. series[i][j] = valeur de la série i le jour j."""
    if not jours:
        return '<p class="vide">Pas encore de données.</p>'
    totaux = [sum(s[j] for s in series) for j in range(len(jours))]
    haut = max(totaux + [1])
    largeur, hauteur, gauche, bas = 720, 200, 36, 22
    pas = (largeur - gauche) / max(len(jours), 7)
    epais = min(pas * 0.6, 34)
    echelle = (hauteur - bas - 12) / haut
    svg = [f'<svg viewBox="0 0 {largeur} {hauteur}" role="img" aria-label="{e(", ".join(noms))} par jour">']
    for part in (0, 0.5, 1):
        y = hauteur - bas - haut * part * echelle
        svg.append(f'<line class="grille" x1="{gauche}" x2="{largeur}" y1="{y:.1f}" y2="{y:.1f}"/>')
        svg.append(f'<text class="axe" x="{gauche - 6}" y="{y + 4:.1f}" text-anchor="end">{round(haut * part)}</text>')
    saut = max(1, len(jours) // 10)
    for j, date in enumerate(jours):
        x = gauche + j * pas + (pas - epais) / 2
        y = hauteur - bas
        detail = f"{jour(date)} · " + " · ".join(f"{n} : {s[j]}" for n, s in zip(noms, series))
        for i, s in enumerate(series):
            h = s[j] * echelle
            if h <= 0:
                continue
            y -= h
            svg.append(f'<rect class="s{i + 1}" x="{x:.1f}" y="{y:.1f}" width="{epais:.1f}" height="{max(h - 2, 1):.1f}" rx="2"/>')
        svg.append(f'<rect class="survol" x="{gauche + j * pas:.1f}" y="0" width="{pas:.1f}" height="{hauteur - bas}"><title>{e(detail)}</title></rect>')
        if j % saut == 0:
            svg.append(f'<text class="axe" x="{x + epais / 2:.1f}" y="{hauteur - 6}" text-anchor="middle">{jour(date)}</text>')
    svg.append("</svg>")
    legende = ""
    if len(noms) > 1:
        legende = '<p class="legende">' + "".join(f'<span><i class="s{i + 1}"></i>{e(n)}</span>' for i, n in enumerate(noms)) + "</p>"
    chiffres = table(["Jour", *noms], [[jour(d), *(s[j] for s in series)] for j, d in enumerate(jours)])
    return f"{legende}{''.join(svg)}<details><summary>Voir les chiffres</summary>{chiffres}</details>"


def tuile(titre, valeur, detail):
    return f'<div class="tuile"><span>{e(titre)}</span><strong>{e(valeur)}</strong><small>{e(detail)}</small></div>'


def part(n, total):
    return f"{round(100 * n / total)} %" if total else "–"


def moyenne(valeurs):
    return f"{sum(valeurs) / len(valeurs):.1f}".replace(".", ",") if valeurs else "–"


def bilan(parties):
    """Commencées, terminées, gagnées, réussite et moyenne d'essais d'un lot de parties."""
    fins = [p for p in parties if p["type"] == "fin"]
    gagnees = [p for p in fins if p["resultat"] == "gagne"]
    return [sum(p["type"] == "debut" for p in parties), len(fins), len(gagnees),
            part(len(gagnees), len(fins)), moyenne([p["essais"] for p in gagnees])]


def section_interactions(evenements):
    """Ce que les visiteurs ont fait, d'après les messages de leur navigateur (src/mesure.ts)."""
    titre = "<h2>Interactions des visiteurs"
    if not evenements:
        return f"""{titre}</h2><p class="vide">Rien pour l'instant : le compteur part de la mise en ligne de la mesure, puis du prochain <code>--actualiser</code>.</p>""", []

    aujourdhui = dt.datetime.now(PARIS).date()
    debut = max(evenements[0]["quand"].date(), aujourdhui - dt.timedelta(days=29))
    jours = [debut + dt.timedelta(days=i) for i in range((aujourdhui - debut).days + 1)]
    recents = [v for v in evenements if v["quand"].date() >= debut]
    hebergeurs = [v for v in recents if HEBERGEURS.search(v["operateur"] or "")]
    recents = [v for v in recents if not HEBERGEURS.search(v["operateur"] or "")]
    vues = [v for v in recents if v["type"] == "page"]
    parties = [v for v in recents if v["type"] != "page"]

    def compter(lignes, depuis):
        return sum((aujourdhui - l["quand"].date()).days < depuis for l in lignes)

    def detail(lignes):
        return f"aujourd'hui : {compter(lignes, 1)} · 7 jours : {compter(lignes, 7)}"

    vues_jour = collections.Counter(v["quand"].date() for v in vues)
    par_jour = collections.Counter((p["quand"].date(), p["type"], p["resultat"] == "gagne") for p in parties)
    gagnees = [par_jour[(j, "fin", True)] for j in jours]
    manquees = [par_jour[(j, "fin", False)] for j in jours]
    # Une partie finie après minuit est comptée le lendemain de son début : jamais moins de zéro.
    laissees = [max(0, par_jour[(j, "debut", False)] - g - m) for j, g, m in zip(jours, gagnees, manquees)]

    jeux = [
        [f"{JEUX[jeu]}, {MODES[mode]}", *bilan(lot), sum(p["langue"] == "en" for p in lot if p["type"] == "debut"),
         sum(p["langue"] == "fr" for p in lot if p["type"] == "debut")]
        for jeu in JEUX for mode in MODES
        if (lot := [p for p in parties if (p["jeu"], p["mode"]) == (jeu, mode)])
    ]
    choix = [
        [f"{GROUPES[groupe]}, {NIVEAUX[niveau]}", *bilan(lot)]
        for groupe in GROUPES for niveau in NIVEAUX
        if (lot := [p for p in parties if (p["groupe"], p["niveau"]) == (groupe, niveau)])
    ]
    pages = collections.Counter(v["chemin"] for v in vues)
    arrivees = [v for v in vues if v["referent_hote"]]  # vide : le visiteur était déjà sur le site
    provenance = collections.Counter(v["referent_hote"] for v in arrivees)
    entrees = collections.defaultdict(collections.Counter)
    for v in arrivees:
        entrees[v["chemin"]][v["referent_hote"]] += 1
    table_entrees = sorted(
        ([chemin, sum(sites.values()), part(sum(sites.values()), len(arrivees)),
          ", ".join(f"{site} {n}" for site, n in sites.most_common(3))] for chemin, sites in entrees.items()),
        key=lambda r: (-r[1], r[0]))[:20]
    pays = collections.Counter(v["pays"] or "?" for v in vues)
    langues = collections.Counter(v["langue"] for v in vues)
    colonnes = ["Commencées", "Terminées", "Gagnées", "Réussite", "Essais"]

    corps = f"""
{titre} <small>du {jour(debut)} au {jour(aujourdhui)}, relevé le {moment(dt.datetime.fromtimestamp(BASE_LOGS.stat().st_mtime, PARIS))}</small></h2>
<section><h3>Parties par jour</h3>
{barres(jours, [gagnees, manquees, laissees], ["Gagnées", "Non trouvées", "Laissées en cours"])}</section>
<section><h3>Par jeu</h3>
{table(["Jeu", *colonnes, "En anglais", "En français"], jeux, "Aucune partie.")}
<p class="note">Une partie commence au premier essai ou au premier indice passé. « Essais » : moyenne des parties gagnées, en indices ouverts au Profil (sur 6) et en joueurs proposés au Portrait.</p></section>
<section><h3>Par choix de joueurs et de niveau</h3>
{table(["Choix", *colonnes[:4]], [c[:5] for c in choix], "Aucune partie.")}</section>
<section><h3>Pages vues par jour</h3>{barres(jours, [[vues_jour[j] for j in jours]], ["Pages vues"])}</section>
<section><h3>Pages d'arrivée</h3>
{table(["Première page vue", "Arrivées", "Part", "Venus surtout de"], table_entrees, "Aucune arrivée.")}
<p class="note">La page par laquelle on entre sur le site. « (direct) » : adresse tapée, favori, ou application qui ne dit pas d'où vient le lien.</p></section>
<div class="duo">
<section><h3>Pages les plus vues</h3>{table(["Page", "Vues"], [list(x) for x in pages.most_common(20)])}</section>
<section><h3>D'où viennent les visites</h3>{table(["Site", "Arrivées"], [list(x) for x in provenance.most_common(10)], "Aucune arrivée.")}
<h3 class="suite">Pays</h3>{table(["Pays", "Vues"], [list(x) for x in pays.most_common(10)])}</section>
</div>
<p class="note">Compté par le navigateur : la plupart des robots n'y sont pas. {len(hebergeurs)} messages venus d'hébergeurs écartés. Un visiteur qui bloque le JavaScript, ou qui a refusé la mesure, n'y est pas non plus.</p>"""

    commencees = [p for p in parties if p["type"] == "debut"]
    terminees = [p for p in parties if p["type"] == "fin"]
    tuiles = [
        tuile("Pages vues", len(vues), detail(vues)),
        tuile("Arrivées sur le site", len(arrivees), detail(arrivees)),
        tuile("Parties commencées", len(commencees), detail(commencees)),
        tuile("Parties terminées", len(terminees), detail(terminees)),
        tuile("Parties gagnées", part(sum(gagnees), len(terminees)), f"{sum(gagnees)} sur {len(terminees)} terminées"),
        tuile("Lecture en anglais", part(langues["en"], len(vues)), f"{langues['en']} pages, {langues['fr']} en français"),
    ]
    return corps, tuiles


def section_journal(logs):
    if not logs:
        return "<h2>Journal des requêtes</h2><p class=\"vide\">Aucun export : lance <code>journal/exporter.sh</code>.</p>", []

    premier, dernier = logs[0]["quand"].date(), logs[-1]["quand"].date()
    jours = [premier + dt.timedelta(days=i) for i in range((dernier - premier).days + 1)][-30:]
    par_jour = collections.Counter((l["quand"].date(), l["acteur"]) for l in logs if page_lue(l))
    series = [[par_jour[(j, nom)] for j in jours] for nom in SERIES]
    acteurs = collections.Counter(l["acteur"] for l in logs)

    robots = collections.defaultdict(list)
    for l in logs:
        if l["categorie"] in ("ia", "moteur") and l["acteur"] != "Scanners":
            fiable = "réseau inattendu" if l["acteur"] == "Faux robots" else (
                "réseau attendu" if l["robot"] in RESEAUX else "non vérifiable")
            robots[(l["robot"], "IA" if l["categorie"] == "ia" else "Moteur", fiable)].append(l)
    table_robots = sorted(
        ([nom, genre, fiable, len(g), len({l["chemin"] for l in g if page_lue(l)}), moment(g[-1]["quand"])]
         for (nom, genre, fiable), g in robots.items()),
        key=lambda r: (r[2] == "réseau inattendu", r[1], -r[3]),
    )

    pages = collections.defaultdict(lambda: collections.defaultdict(list))
    for l in logs:
        if page_lue(l) and l["acteur"] in SERIES:
            pages[l["chemin"]][l["acteur"]].append(l)
    table_pages = []
    for chemin, par in pages.items():
        ia, moteurs, humains = par.get(SERIES[0], []), par.get(SERIES[1], []), par.get(SERIES[3], [])
        table_pages.append([
            chemin, len(ia), moment(ia[0]["quand"]) if ia else "–",
            len(moteurs), moment(moteurs[0]["quand"]) if moteurs else "–", len(humains),
        ])
    table_pages.sort(key=lambda r: (-(r[1] + r[3]), -r[5], r[0]))

    langues = collections.Counter((l["acteur"], l["langue"]) for l in logs if page_lue(l))
    table_langues = [[n, langues[(n, "en")], langues[(n, "fr")]] for n in SERIES]

    sources = collections.Counter(
        l["referent_hote"] or "(direct)" for l in logs if page_lue(l) and l["acteur"] == SERIES[3])
    markdown = [
        [moment(l["quand"]), l["chemin"], l["robot"] or l["categorie"], l["operateur"] or "–"]
        for l in logs if l["accept_markdown"] and l["acteur"] != "Faux robots"
    ]
    erreurs = collections.Counter(
        l["chemin"] for l in logs if l["statut"] == 404 and l["acteur"] in SERIES[:2])

    corps = f"""
<h2>Journal des requêtes <small>du {moment(logs[0]["quand"])} au {moment(logs[-1]["quand"])}, heure de Paris</small></h2>
<section><h3>Pages lues par jour</h3>
<p class="note">Pages en code 200 seulement, 30 derniers jours. Scanners, faux robots et hébergeurs exclus.</p>
{barres(jours, series, SERIES)}
<p class="note">Écarté sur toute la période : {acteurs["Scanners"]} requêtes de scanners, {acteurs["Faux robots"]} de faux robots, {acteurs["Hébergeurs"]} venues d'hébergeurs.</p></section>
<section><h3>Robots d'IA et moteurs</h3>
{table(["Robot", "Type", "Contrôle", "Requêtes", "Pages", "Dernier passage"], table_robots)}
<p class="note">« Réseau inattendu » : le user-agent annonce un robot qui ne vient pas de son réseau habituel.</p></section>
<section><h3>Quelles pages sont lues, et quand pour la première fois</h3>
{table(["Page", "IA", "1re lecture IA", "Moteurs", "1re lecture moteur", "Visiteurs"], table_pages)}</section>
<div class="duo">
<section><h3>Anglais ou français</h3>{table(["Qui", "Pages EN", "Pages FR"], table_langues)}</section>
<section><h3>D'où viennent les visiteurs</h3>{table(["Référent", "Pages vues"], [list(x) for x in sources.most_common(10)])}
<p class="note">Estimation : un navigateur hors hébergeur, ce qui inclut tes propres visites.</p></section>
</div>
<div class="duo">
<section><h3>Demandes de Markdown</h3>{table(["Quand", "Page", "Qui", "Réseau"], markdown, "Aucun agent n'a demandé de Markdown.")}</section>
<section><h3>404 rencontrées par les robots IA et moteurs</h3>{table(["Chemin", "Fois"], [list(x) for x in erreurs.most_common(10)], "Aucune.")}</section>
</div>"""

    tuiles = [
        tuile("Requêtes de robots d'IA", acteurs[SERIES[0]], f"pages lues sur 30 jours : {sum(series[0])}"),
        tuile("Requêtes de moteurs", acteurs[SERIES[1]], f"pages lues sur 30 jours : {sum(series[1])}"),
        tuile("Visiteurs probables", sum(series[3]), "pages vues au plus, 30 jours"),
    ]
    return corps, tuiles


def section_google():
    perf, date_perf = lire_json("google-performances.json")
    index, date_index = lire_json("google-search-console.json")
    if not perf:
        return "<h2>Google Search Console</h2><p class=\"vide\">Aucun rapport : lance <code>python3 outils/seo_automatiser.py</code>.</p>", []

    recherche, periode = perf["recherche"], perf["periode"]
    total = (recherche["total"] or [{}])[0]
    ia = (perf["ia"]["web"]["total"] or [{}])[0]
    dates = {dt.date.fromisoformat(r["keys"][0]): r for r in recherche["jours"]}
    jours = sorted(dates)

    def detail(lignes, forme):
        return [[forme(r["keys"][0]), int(r["impressions"]), int(r["clicks"]), round(r["position"], 1)]
                for r in sorted(lignes, key=lambda r: (-r["clicks"], -r["impressions"]))[:15]]

    index = index or []
    indexees = sum(r.get("verdict") == "PASS" for r in index)
    attente = [[court(r["url"]), r.get("coverageState") or "–"] for r in index if r.get("verdict") != "PASS"]
    entetes = ["Impressions", "Clics", "Position"]
    corps = f"""
<h2>Google Search Console <small>du {periode["startDate"]} au {periode["endDate"]}, relevé le {moment(date_perf)}</small></h2>
<section><h3>Impressions par jour</h3>
{barres(jours, [[int(dates[j]["impressions"]) for j in jours]], ["Impressions"])}</section>
<div class="duo">
<section><h3>Recherches</h3>{table(["Recherche", *entetes], detail(recherche["requetes"], str))}
<p class="note">Google masque les recherches trop rares : le total des tuiles est plus complet.</p></section>
<section><h3>Pages</h3>{table(["Page", *entetes], detail(recherche["pages"], court))}</section>
</div>
<section><h3>Indexation : {indexees} pages sur {len(index)} <small>relevé le {moment(date_index)}</small></h3>
{table(["Page non indexée", "État"], attente, "Toutes les pages inspectées sont indexées.")}</section>"""

    tuiles = [
        tuile("Impressions Google", int(total.get("impressions", 0)), f"{int(total.get('clicks', 0))} clics"),
        tuile("Position moyenne", str(round(total.get("position", 0), 1)).replace(".", ",") if total.get("position") else "–", "recherche Google"),
        tuile("Réponses IA de Google", int(ia.get("impressions", 0)), f"impressions, {int(ia.get('clicks', 0))} clics"),
        tuile("Pages indexées", f"{indexees}/{len(index)}", "sur Google"),
    ]
    return corps, tuiles


def section_bing():
    bing, date = lire_json("bing-webmaster.json")
    if not bing:
        return ""

    def explore(valeur):
        trouve = re.search(r"\d+", valeur or "")
        if not trouve:
            return "–"
        quand = dt.datetime.fromtimestamp(int(trouve[0]) / 1000, PARIS)
        return moment(quand) if quand.year > 2000 else "–"

    urls = [[court(u["url"]), explore((u.get("crawlInfo") or {}).get("LastCrawledDate"))] for u in bing["urls"]]
    vues = sum(u[1] != "–" for u in urls)
    trafic = [[r.get("Query", "–"), r.get("Impressions", 0), r.get("Clicks", 0)] for r in bing.get("requêtes") or []]
    return f"""
<h2>Bing <small>relevé le {moment(date)}</small></h2>
<div class="duo">
<section><h3>Recherches</h3>{table(["Recherche", "Impressions", "Clics"], trafic, "Bing ne publie pas encore de chiffres.")}</section>
<section><h3>Exploration : {vues} pages sur {len(urls)}</h3>
<details><summary>Voir les pages</summary>{table(["Page", "Dernière exploration"], urls)}</details></section>
</div>"""


STYLE = """
:root{color-scheme:light;--fond:#f6f6f4;--carte:#fff;--texte:#191919;--doux:#666;--trait:#e4e4e0;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--fond:#111;--carte:#191919;--texte:#efefef;--doux:#9c9c9c;--trait:#2e2e2e;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05}}
*{box-sizing:border-box}
body{margin:0;background:var(--fond);color:var(--texte);font:14px/1.45 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:24px 16px 48px}
h1{margin:0;font-size:24px}h2{margin:32px 0 12px;font-size:18px}h3{margin:0 0 8px;font-size:15px}
small,.note,.vide{color:var(--doux);font-weight:400;font-size:12px}
.alerte{border:1px solid var(--s4);border-radius:8px;padding:8px 12px}
.tuiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0 12px}.tuiles:empty{display:none}
.tuile,section{background:var(--carte);border:1px solid var(--trait);border-radius:10px;padding:14px;min-width:0}
.tuile strong{display:block;font-size:28px}.tuile span{font-size:12px}.tuile small{display:block}
section{margin-bottom:12px}
.suite{margin-top:16px}
.duo{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px}
.defile{overflow-x:auto;max-height:420px}
table{border-collapse:collapse;width:100%}
td:first-child{overflow-wrap:anywhere;min-width:9em}
th,td{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid var(--trait)}
td+td{white-space:nowrap}
th{font-size:12px;color:var(--doux);font-weight:600}
.n{text-align:right;font-variant-numeric:tabular-nums}
svg{width:100%;height:auto;display:block}
.grille{stroke:var(--trait)}.axe{fill:var(--doux);font-size:11px}
.survol{fill:transparent}.survol:hover{fill:var(--texte);fill-opacity:.06}
rect.s1{fill:var(--s1)}rect.s2{fill:var(--s2)}rect.s3{fill:var(--s3)}rect.s4{fill:var(--s4)}
.legende{display:flex;flex-wrap:wrap;gap:14px;margin:0 0 8px;font-size:12px}
.legende i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
i.s1{background:var(--s1)}i.s2{background:var(--s2)}i.s3{background:var(--s3)}i.s4{background:var(--s4)}
summary{cursor:pointer;color:var(--doux);font-size:12px;margin-top:6px}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--actualiser", action="store_true", help="Redemande les données avant de construire la page.")
    args = parser.parse_args()
    echecs = actualiser() if args.actualiser else []

    logs = lire_logs()
    classer(logs)
    interactions, tuiles_interactions = section_interactions(lire_logs("evenements"))
    journal, tuiles_journal = section_journal(logs)
    if tuiles_interactions:
        tuiles_journal.pop()  # « Visiteurs probables » : les pages vues mesurées sont plus justes
    google, tuiles_google = section_google()
    alerte = ""
    if echecs:
        alerte = f'<p class="alerte">Mise à jour ratée pour : {e(", ".join(echecs))}. Les chiffres concernés sont les précédents.</p>'

    page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Extra Pass : tableau de bord</title><style>{STYLE}</style></head>
<body><main><h1>Extra Pass : tableau de bord</h1>
<small>Généré le {moment(dt.datetime.now(PARIS))}</small>{alerte}
<div class="tuiles">{"".join(tuiles_interactions)}</div>
{interactions}
<h2>Robots et recherche</h2>
<div class="tuiles">{"".join(tuiles_google + tuiles_journal)}</div>
{journal}{google}{section_bing()}
</main></body></html>"""

    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8")
    print(f"Tableau de bord : {SORTIE}")


if __name__ == "__main__":
    main()
