# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools", "brotli"]
# ///
"""Images du site, une par langue, à partir de src/data/ :
- images de partage générales : public/partage.png (français) et public/share.png (anglais) ;
- couvertures d'articles : public/couvertures/<article>-fr.png et -en.png (les deux cartes de tirs
  de src/data/cartes.json, en grand, avec un titre court) ;
- couverture des départs à 0-4 : un point par équipe (src/data/depart-0-4.json) ;
- couvertures des jeux et des fiches : même dossier, un titre et un motif (cartes d'indices, grille,
  ou le chiffre moyen de la ligue, lu dans src/data/).

Depuis la racine du site, après `npm install` (pour les polices) :

    uv run outils/images_partage.py
"""

import json
import math
import re
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[1]
POLICES = RACINE / "node_modules/@fontsource/barlow-condensed/files"
FOND, BLANC, JAUNE = (35, 64, 224), (255, 255, 255), (255, 214, 10)  # --bleu, blanc, --jaune
NOM = "Extra Pass"

saisons = json.loads((RACINE / "src/data/saisons.json").read_text())
avant = next(s for s in saisons if s["an"] == 1997)
apres = saisons[-1]


def pct(v: float, lang: str) -> str:
    return f"{v:.1f}%" if lang == "en" else f"{v:.1f} %".replace(".", ",")


TEXTES = {
    "fr": {
        "titre": "Le tir à mi-distance disparaît",
        "avant": pct(avant["mi"], "fr"), "apres": pct(apres["mi"], "fr"),
        "legende_avant": f"des tirs NBA en {avant['saison']}", "legende_apres": f"en {apres['saison']}",
        "fichier": "partage.png",
    },
    "en": {
        "titre": "The midrange shot is disappearing",
        "avant": pct(avant["mi"], "en"), "apres": pct(apres["mi"], "en"),
        "legende_avant": f"of NBA shots in {avant['saison']}", "legende_apres": f"in {apres['saison']}",
        "fichier": "share.png",
    },
}

# Mise en page de l'image d'origine : (texte, graisse, corps, position, couleur).
MISE_EN_PAGE = [
    ("titre", 800, 60, (72, 58), BLANC),
    ("avant", 800, 170, (72, 158), JAUNE),
    ("apres", 800, 170, (582, 158), JAUNE),
    ("legende_avant", 800, 38, (72, 348), BLANC),
    ("legende_apres", 800, 38, (582, 348), BLANC),
    ("marque", 800, 38, (72, 442), BLANC),
]


def police(poids: int, corps: int, dossier: Path) -> ImageFont.FreeTypeFont:
    ttf = dossier / f"bc-{poids}.ttf"
    if not ttf.exists():
        f = TTFont(POLICES / f"barlow-condensed-latin-{poids}-normal.woff2")
        f.flavor = None
        f.save(ttf)
    return ImageFont.truetype(str(ttf), corps)


BLEU, TRAIT = (35, 64, 224), (124, 134, 174)  # couleurs des cartes de tirs du site (Carte.astro)
CARTES = json.loads((RACINE / "src/data/cartes.json").read_text())
CARRE = re.compile(r"M(-?[\d.]+) (-?[\d.]+)h([\d.]+)v([\d.]+)h-?[\d.]+z")


def carte(an: int, largeur: int, sur: int = 3) -> Image.Image:
    """La carte de tirs d'une saison, comme Carte.astro (repère de 500 × 352), dessinée en suréchantillonnant."""
    e = largeur / 500 * sur
    img = Image.new("RGB", (round(500 * e), round(352 * e)), BLANC)
    d = ImageDraw.Draw(img)
    w = max(1, round(2 * e))
    d.line([(30 * e, 2 * e), (30 * e, 139.5 * e)], fill=TRAIT, width=w)
    d.line([(470 * e, 2 * e), (470 * e, 139.5 * e)], fill=TRAIT, width=w)
    angle = math.degrees(math.atan2(139.5 - 50, 470 - 250))  # arc à 3 points, centré sur le cercle (250, 50)
    r = 237.5 * e
    d.arc([250 * e - r, 50 * e - r, 250 * e + r, 50 * e + r], start=angle, end=180 - angle, fill=TRAIT, width=w)
    d.line([(170 * e, 2 * e), (170 * e, 192 * e), (330 * e, 192 * e), (330 * e, 2 * e)], fill=TRAIT, width=w, joint="curve")
    d.ellipse([190 * e, 132 * e, 310 * e, 252 * e], outline=TRAIT, width=w)
    d.ellipse([242 * e, 42 * e, 258 * e, 58 * e], outline=TRAIT, width=w)
    for m in CARRE.finditer(CARTES[str(an)]):
        x, y, cx, cy = map(float, m.groups())
        d.rectangle([x * e, y * e, (x + cx) * e, (y + cy) * e], fill=BLEU)
    return img.resize((largeur, round(352 * largeur / 500)), Image.LANCZOS)


COUVERTURES = {  # article -> titre court par langue
    "mi-distance": {"fr": "La mi-distance s’efface", "en": "The midrange is fading"},
}


def couverture(article: str, lang: str, tmp: Path) -> Image.Image:
    img = Image.new("RGB", (1200, 630), FOND)
    d = ImageDraw.Draw(img)
    d.text((56, 30), COUVERTURES[article][lang], font=police(800, 64, tmp), fill=BLANC)
    largeur, marge, ecart = 524, 56, 40
    for i, s in enumerate((avant, apres)):
        x = marge + i * (largeur + ecart)
        legende = police(800, 36, tmp)
        d.text((x, 124), s["saison"], font=legende, fill=BLANC)
        part = f"{pct(s['mi'], lang)} {'à mi-distance' if lang == 'fr' else 'midrange'}"
        d.text((x + largeur - d.textlength(part, font=legende), 124), part, font=legende, fill=JAUNE)
        c = carte(s["an"], largeur)
        masque = Image.new("L", c.size, 0)
        ImageDraw.Draw(masque).rounded_rectangle([0, 0, c.size[0] - 1, c.size[1] - 1], radius=12, fill=255)
        img.paste(c, (x, 176), masque)
    d.text((marge, 566), NOM, font=police(800, 30, tmp), fill=BLANC)
    return img


def couverture_departs(lang: str, tmp: Path, sur: int = 3) -> Image.Image:
    """Départs à 0-4 : un point par équipe, rangé selon son pourcentage de victoires final. En jaune, les qualifiées."""
    d04 = json.loads((RACINE / "src/data/depart-0-4.json").read_text())
    t = {
        "fr": {"titre": "0-4, et après ?", "sous": f"{d04['qualifiees']} équipes sur {d04['departs']} vont en playoffs", "axe": "part de victoires en fin de saison"},
        "en": {"titre": "0-4. Now what?", "sous": f"{d04['qualifiees']} of {d04['departs']} teams made the playoffs", "axe": "final winning percentage"},
    }[lang]
    img = Image.new("RGB", (1200 * sur, 630 * sur), FOND)
    d = ImageDraw.Draw(img)
    f = lambda corps: police(800, corps * sur, tmp)
    ecrire = lambda x, y, texte, corps, couleur, ancre="la": d.text((x * sur, y * sur), texte, font=f(corps), fill=couleur, anchor=ancre)
    ecrire(56, 40, t["titre"], 104, BLANC)
    ecrire(56, 158, t["sous"], 46, JAUNE)
    # Colonnes de 4 points de pourcentage, de 8 à 84 % ; les non-qualifiées en bas de chaque colonne.
    pas, debut, gauche, sol, rayon = 57, 8, 58, 540, 11
    x = lambda pct_: gauche + (pct_ - debut) / 4 * pas
    colonnes: dict[int, list[int]] = {}
    for valeur, qualifiee in d04["points"]:
        colonnes.setdefault(int((valeur - debut) // 4), []).append(qualifiee)
    for c, points in colonnes.items():
        for i, qualifiee in enumerate(sorted(points)):  # deux points de front
            cx = gauche + c * pas + pas / 2 + (-13 if i % 2 == 0 else 13)
            cy = sol - 16 - (i // 2) * 26
            d.ellipse([(cx - rayon) * sur, (cy - rayon) * sur, (cx + rayon) * sur, (cy + rayon) * sur], fill=JAUNE if qualifiee else (140, 156, 243))
    d.line([(gauche * sur, sol * sur), ((1200 - 58) * sur, sol * sur)], fill=BLANC, width=2 * sur)
    for v in (20, 40, 60, 80):
        ecrire(x(v), sol + 10, pct(v, lang).replace(",0", "").replace(".0", ""), 28, BLANC, "ma")
    dallas = d04["dallas"]
    ecrire(1200 - 56, sol - 78, f"Dallas {dallas['an']}-{(dallas['an'] + 1) % 100:02d}", 30, JAUNE, "ra")
    ecrire(56, sol + 46, NOM, 30, BLANC)
    ecrire(1200 - 56, sol + 48, t["axe"], 28, BLANC, "ra")
    return img.resize((1200, 630), Image.LANCZOS)


def lire(nom: str) -> dict:
    return json.loads((RACINE / f"src/data/{nom}.json").read_text())


def fiche(nom: str, valeur: str, saison: str, fr: str = "moyenne NBA {}", en: str = "{} NBA average") -> dict:
    return {
        "fr": {"titre": nom, "sous": "Définition, formule et repères", "valeur": valeur.replace(".", ","), "legende": fr.format(saison)},
        "en": {"titre": nom, "sous": "Definition, formula, benchmarks", "valeur": valeur.replace(" ", ""), "legende": en.format(saison)},
    }


efg, ts, per, usg, pace = lire("efg"), lire("true-shooting"), lire("per"), lire("usg"), lire("pace")
ratings = lire("ratings")
AFFICHES = {  # page -> textes par langue ; sans « valeur », le motif est celui du jeu
    "profil": {
        "fr": {"titre": "Le Profil", "sous": "Devine le joueur NBA à ses stats", "bas": "Un joueur par jour"},
        "en": {"titre": "The Stat Sheet", "sous": "Guess the NBA player from his stats", "bas": "A new player every day"},
    },
    "portrait": {
        "fr": {"titre": "Le Portrait", "sous": "Trouve le joueur NBA caché", "bas": "Un joueur par jour"},
        "en": {"titre": "The Portrait", "sous": "Guess the hidden NBA player", "bas": "A new player every day"},
    },
    "true-shooting": fiche("True Shooting", f"{ts['reperes']['moyenne']:.1f} %", ts["saison"]),
    "efg": fiche("eFG%", f"{efg['reperes']['moyenne']:.1f} %", efg["saison"]),
    "per": fiche("PER", f"{per['reperes']['moyenne']:.0f}", per["saison"]),
    "usage-rate": fiche("USG%", f"{usg['reperes']['moyenne']:.1f} %", usg["saison"]),
    "pace": fiche("Pace", f"{pace['reperes']['moyenne']:.1f}", pace["saison"]),
    "offensive-rating": fiche("Offensive Rating", f"{ratings['moyenne']:.1f}", ratings["saison"]),
    "defensive-rating": fiche("Defensive Rating", f"{ratings['moyenne']:.1f}", ratings["saison"]),
    # La moyenne du net rating est toujours 0 : on montre le meilleur de la ligue.
    "net-rating": fiche("Net Rating", f"+{ratings['net']['premier']['net_rating']:.1f}", ratings["saison"], "meilleur de la NBA, {}", "best in the NBA, {}"),
}


def affiche(page: str, lang: str, tmp: Path) -> Image.Image:
    t = AFFICHES[page][lang]
    img = Image.new("RGB", (1200, 630), FOND)
    d = ImageDraw.Draw(img)

    def ecrire(texte, corps, x, y, couleur, droite):
        """Écrit sans dépasser `droite` : réduit le corps si besoin."""
        while d.textlength(texte, font=police(800, corps, tmp)) > droite - x:
            corps -= 2
        d.text((x, y), texte, font=police(800, corps, tmp), fill=couleur)

    gauche = 640 if "valeur" in t else 700
    ecrire(t["titre"], 124, 72, 150, BLANC, gauche)
    ecrire(t["sous"], 50, 72, 306, BLANC, gauche)
    if "valeur" in t:
        ecrire(t["valeur"], 210, 700, 150, JAUNE, 1140)
        ecrire(t["legende"], 42, 704, 380, BLANC, 1140)
    else:
        ecrire(t["bas"], 42, 72, 384, JAUNE, gauche)
        clair = (64, 90, 236)
        if page == "profil":  # six cartes d'indices, une seule ouverte
            for i in range(6):
                x, y = 760 + i % 2 * 190, 96 + i // 2 * 150
                d.rounded_rectangle([x, y, x + 170, y + 130], radius=14, fill=JAUNE if i == 0 else clair)
                signe = "PTS" if i == 0 else "?"
                f = police(800, 64, tmp)
                d.text((x + 85, y + 65), signe, font=f, fill=FOND if i == 0 else BLANC, anchor="mm")
        else:  # la grille d'attributs qui se remplit
            for ligne, justes in enumerate(((1,), (0, 2), (0, 1, 3), (0, 1, 2, 3))):
                for col in range(4):
                    x, y = 760 + col * 96, 122 + ligne * 96
                    d.rounded_rectangle([x, y, x + 84, y + 84], radius=12, fill=JAUNE if col in justes else clair)
    d.text((72, 540), NOM, font=police(800, 38, tmp), fill=BLANC)
    return img


def main():
    with tempfile.TemporaryDirectory() as tmp:
        (RACINE / "public/couvertures").mkdir(exist_ok=True)
        for article in COUVERTURES:
            for lang in ("fr", "en"):
                cible = RACINE / "public/couvertures" / f"{article}-{lang}.png"
                couverture(article, lang, Path(tmp)).save(cible, optimize=True)
                print(f"{cible.relative_to(RACINE)} ({lang})")
        for lang in ("fr", "en"):
            cible = RACINE / "public/couvertures" / f"depart-0-4-{lang}.png"
            couverture_departs(lang, Path(tmp)).save(cible, optimize=True)
            print(f"{cible.relative_to(RACINE)} ({lang})")
        for page in AFFICHES:
            for lang in ("fr", "en"):
                cible = RACINE / "public/couvertures" / f"{page}-{lang}.png"
                affiche(page, lang, Path(tmp)).save(cible, optimize=True)
                print(f"{cible.relative_to(RACINE)} ({lang})")
        for lang, textes in TEXTES.items():
            img = Image.new("RGB", (1200, 630), FOND)
            d = ImageDraw.Draw(img)
            for cle, poids, corps, position, couleur in MISE_EN_PAGE:
                texte = NOM if cle == "marque" else textes[cle]
                font = police(poids, corps, Path(tmp))
                assert d.textbbox(position, texte, font=font)[2] <= 1140, f"{lang} : « {texte} » déborde"
                d.text(position, texte, font=font, fill=couleur)
            cible = RACINE / "public" / textes["fichier"]
            img.save(cible, optimize=True)
            print(f"{cible.relative_to(RACINE)} ({lang})")


if __name__ == "__main__":
    main()
