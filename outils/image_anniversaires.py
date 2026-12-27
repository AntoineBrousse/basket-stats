# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools", "brotli"]
# ///
"""Image de partage de « Quel joueur NBA est né le même jour que toi ? » : public/couvertures/anniversaire-fr.png et -en.png.

Une page de calendrier au jour de naissance du meilleur marqueur de l'histoire, lue dans
src/data/anniversaires.json. Depuis la racine du site, après `npm install` (pour les polices) :

    uv run outils/image_anniversaires.py
"""

import json
import tempfile
from pathlib import Path

from images_partage import BLANC, FOND, JAUNE, NOM, RACINE, police
from PIL import Image, ImageDraw

d = json.loads((RACINE / "src/data/anniversaires.json").read_text())
star = d["joueurs"][0]
_, mois, jour = (int(x) for x in star[2].split("-"))
ENCRE = (16, 20, 38)
TITRE = {"fr": ["Quel joueur NBA", "est né le même", "jour que toi ?"], "en": ["Which NBA", "players share", "your birthday?"]}
MOIS = {
    "fr": ["JANV.", "FÉVR.", "MARS", "AVRIL", "MAI", "JUIN", "JUIL.", "AOÛT", "SEPT.", "OCT.", "NOV.", "DÉC."],
    "en": ["JAN.", "FEB.", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUG.", "SEPT.", "OCT.", "NOV.", "DEC."],
}

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for lang in ("fr", "en"):
        img = Image.new("RGB", (1200, 630), FOND)
        t = ImageDraw.Draw(img)
        corps = 104 if lang == "fr" else 118
        for i, ligne in enumerate(TITRE[lang]):
            t.text((72, 100 + i * (corps - 4)), ligne, font=police(800, corps, tmp), fill=BLANC)
        t.text((72, 540), NOM, font=police(800, 38, tmp), fill=BLANC)
        # Page de calendrier : bandeau jaune du mois, grand jour, nom du joueur dessous.
        x0, y0, x1, y1 = 800, 90, 1128, 470
        t.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=BLANC)
        t.rounded_rectangle([x0, y0, x1, y0 + 96], radius=22, fill=JAUNE)
        t.rectangle([x0, y0 + 60, x1, y0 + 96], fill=JAUNE)
        t.text(((x0 + x1) / 2, y0 + 50), MOIS[lang][mois - 1], font=police(800, 64, tmp), fill=ENCRE, anchor="mm")
        t.text(((x0 + x1) / 2, y0 + 220), str(jour), font=police(800, 220, tmp), fill=ENCRE, anchor="mm")
        t.text(((x0 + x1) / 2, y1 + 50), star[1], font=police(800, 46, tmp), fill=BLANC, anchor="mm")
        cible = RACINE / f"public/couvertures/anniversaire-{lang}.png"
        img.save(cible, optimize=True)
        print(cible.relative_to(RACINE))
