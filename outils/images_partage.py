# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools", "brotli"]
# ///
"""Images de partage du site, une par langue, à partir de src/data/saisons.json :
public/partage.png (français) et public/share.png (anglais).

Depuis la racine du site, après `npm install` (pour les polices) :

    uv run outils/images_partage.py
"""

import json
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


def main():
    with tempfile.TemporaryDirectory() as tmp:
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
