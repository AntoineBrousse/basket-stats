"""Chemins et constantes partagés par tout le pipeline."""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]  # dossier basket-stats/
BRUT = RACINE / "donnees-brutes"  # téléchargements, jamais retéléchargés
BASE = RACINE / "base"
PARQUET = BASE / "parquet"
DUCKDB = BASE / "nba.duckdb"

PREMIERE_SAISON = 1946  # 1946-47 : début des box scores NBA.com
PREMIERE_SAISON_DETAIL = 1996  # 1996-97 : début des tirs et des actions
SAISON_EN_COURS = 2026  # 2026-27 : absente des fichiers GitHub, lue sur NBA.com
MEMOIRE = "4GB"

# Préfixe du match_id (3 premiers caractères) -> phase
PHASES = {"002": "saison", "004": "playoffs", "005": "play-in", "006": "finale coupe"}


def saison_txt(annee: int) -> str:
    """1999 -> '1999-00'."""
    return f"{annee}-{(annee + 1) % 100:02d}"


def chemin_parquet(table: str, annee: int) -> Path:
    return PARQUET / table / f"{annee}.parquet"
