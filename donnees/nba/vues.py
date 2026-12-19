"""Recrée nba.duckdb : uniquement des vues sur les fichiers Parquet (rien n'y est copié)."""

from .config import DUCKDB, PARQUET
from .stockage import connexion
from pathlib import Path


def creer() -> list[str]:
    DUCKDB.parent.mkdir(parents=True, exist_ok=True)
    texte = (Path(__file__).with_name("vues.sql")).read_text().replace("{P}", str(PARQUET))
    instructions = [i.strip() for i in texte.split(";") if i.strip() and not all(
        l.startswith("--") for l in i.strip().splitlines())]
    con = connexion(DUCKDB)
    absentes = []
    for i in instructions:
        try:
            con.execute(i).fetchall()
        except Exception as e:  # table pas encore construite
            nom = i.split("VIEW", 1)[1].split()[0] if "VIEW" in i else i[:40]
            absentes.append(f"{nom} ({type(e).__name__})")
    con.close()
    return absentes
