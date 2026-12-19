"""Fichiers de github.com/shufinskiy/nba_data : un .tar.xz par famille et par saison."""

import shutil
import tarfile
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import requests

from ..config import BRUT

DOSSIER = BRUT / "github"
LISTE = "https://raw.githubusercontent.com/shufinskiy/nba_data/main/list_data.txt"


def _liste() -> dict[str, str]:
    fichier = DOSSIER / "list_data.txt"
    if not fichier.exists() or time.time() - fichier.stat().st_mtime > 7 * 86400:
        DOSSIER.mkdir(parents=True, exist_ok=True)
        r = requests.get(LISTE, timeout=60)
        r.raise_for_status()
        fichier.write_text(r.text)
    lignes = [l.split("=", 1) for l in fichier.read_text().splitlines() if "=" in l]
    return {nom: url for nom, url in lignes}


def nom(famille: str, annee: int, playoffs: bool = False) -> str:
    return f"{famille}_po_{annee}" if playoffs else f"{famille}_{annee}"


def existe(famille: str, annee: int, playoffs: bool = False) -> bool:
    return nom(famille, annee, playoffs) in _liste()


def telecharger(famille: str, annee: int, playoffs: bool = False) -> Path | None:
    """Renvoie le .tar.xz local (téléchargé une seule fois), ou None s'il n'existe pas."""
    n = nom(famille, annee, playoffs)
    fichier = DOSSIER / f"{n}.tar.xz"
    if fichier.exists():
        return fichier
    url = _liste().get(n)
    if url is None:
        return None
    DOSSIER.mkdir(parents=True, exist_ok=True)
    print(f"  téléchargement {n}")
    for essai in range(4):
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                partiel = fichier.with_suffix(".partiel")
                with open(partiel, "wb") as f:
                    shutil.copyfileobj(r.raw, f)
            partiel.rename(fichier)
            return fichier
        except requests.RequestException:
            if essai == 3:
                raise
            time.sleep(5 * (essai + 1))


@contextmanager
def csv(famille: str, annee: int, playoffs: bool = False):
    """Décompresse le CSV dans un dossier temporaire le temps du traitement."""
    archive = telecharger(famille, annee, playoffs)
    if archive is None:
        yield None
        return
    tmp = Path(tempfile.mkdtemp(prefix="nba_", dir=BRUT))
    try:
        with tarfile.open(archive, "r:xz") as t:
            membres = [m for m in t.getmembers() if m.isfile() and m.name.endswith(".csv")]
            assert len(membres) == 1, f"{archive.name} : {len(membres)} CSV"
            m = membres[0]
            m.name = "donnees.csv"
            t.extract(m, tmp, filter="data")
        yield tmp / "donnees.csv"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
