# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools", "brotli"]
# ///
"""Image de partage de « Quel joueur NBA fait ta taille ? » : public/couvertures/taille-fr.png et -en.png.

Trois barres à l'échelle (le plus petit joueur de l'histoire, la moyenne NBA, le plus grand), lues dans
src/data/tailles.json. Depuis la racine du site, après `npm install` (pour les polices) :

    uv run outils/image_tailles.py
"""

import json
import tempfile
from pathlib import Path

from images_partage import BLANC, FOND, JAUNE, NOM, RACINE, police
from PIL import Image, ImageDraw

d = json.loads((RACINE / "src/data/tailles.json").read_text())
petit, grand, moyenne = d["tailles"][0], d["tailles"][-1], d["moyennes"][-1]["cm"]
CLAIR = (64, 90, 236)
TITRE = {"fr": ["Quel joueur", "NBA fait", "ta taille ?"], "en": ["Which NBA", "players are", "your height?"]}
MOYENNE = {"fr": "Moyenne NBA", "en": "NBA average"}


def affiche(cm: float, lang: str) -> str:
    pouces = round(cm / 2.54)
    return f"{cm / 100:.2f} m".replace(".", ",") if lang == "fr" else f"{pouces // 12}'{pouces % 12}\""


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for lang in ("fr", "en"):
        img = Image.new("RGB", (1200, 630), FOND)
        t = ImageDraw.Draw(img)
        for i, ligne in enumerate(TITRE[lang]):
            t.text((72, 92 + i * 116), ligne, font=police(800, 124, tmp), fill=BLANC)
        t.text((72, 540), NOM, font=police(800, 38, tmp), fill=BLANC)
        barres = [(petit["cm"], petit["histoire"][0]["nom"]), (moyenne, MOYENNE[lang]), (grand["cm"], grand["histoire"][0]["nom"])]
        for i, (cm, nom) in enumerate(barres):
            x, sol, haut = 660 + i * 170, 530, round(cm * 1.85)
            moy = i == 1
            t.rounded_rectangle([x, sol - haut, x + 140, sol], radius=12, fill=JAUNE if moy else CLAIR)
            t.text((x + 70, sol - haut + 34), affiche(cm, lang), font=police(800, 50, tmp), fill=FOND if moy else BLANC, anchor="mm")
            corps = 30
            while t.textlength(nom, font=police(800, corps, tmp)) > 160:
                corps -= 1
            t.text((x + 70, sol + 26), nom, font=police(800, corps, tmp), fill=BLANC, anchor="mm")
        cible = RACINE / f"public/couvertures/taille-{lang}.png"
        img.save(cible, optimize=True)
        print(cible.relative_to(RACINE))
