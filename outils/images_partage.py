# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools", "brotli"]
# ///
"""Images du site, une par langue, à partir de src/data/ :
- images de partage générales : public/partage.png (français) et public/share.png (anglais) ;
- couvertures d'articles : public/couvertures/<article>-fr.png et -en.png (les deux cartes de tirs
  de src/data/cartes.json, en grand, avec un titre court).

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


def main():
    with tempfile.TemporaryDirectory() as tmp:
        (RACINE / "public/couvertures").mkdir(exist_ok=True)
        for article in COUVERTURES:
            for lang in ("fr", "en"):
                cible = RACINE / "public/couvertures" / f"{article}-{lang}.png"
                couverture(article, lang, Path(tmp)).save(cible, optimize=True)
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
