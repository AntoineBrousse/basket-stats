"""Écriture des Parquet (une table, une saison) de façon atomique."""

from pathlib import Path

import duckdb

from .config import MEMOIRE, PARQUET, chemin_parquet


def connexion(fichier: str | Path = ":memory:") -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(fichier))
    con.execute(f"SET memory_limit = '{MEMOIRE}'").fetchall()
    con.execute("SET preserve_insertion_order = false").fetchall()
    return con


def ecrire(con: duckdb.DuckDBPyConnection, requete: str, table: str, annee: int | None = None) -> int:
    """Écrit le résultat de `requete` dans base/parquet/<table>/<annee>.parquet
    (ou base/parquet/<table>.parquet pour une petite table) et renvoie le nombre de lignes."""
    cible = chemin_parquet(table, annee) if annee is not None else PARQUET / f"{table}.parquet"
    cible.parent.mkdir(parents=True, exist_ok=True)
    tmp = cible.with_suffix(".tmp")
    con.execute(f"COPY ({requete}) TO '{tmp}' (FORMAT parquet, COMPRESSION zstd)").fetchall()
    tmp.rename(cible)
    return con.execute(f"SELECT count(*) FROM '{cible}'").fetchall()[0][0]


def existe(table: str, annee: int | None = None) -> bool:
    cible = chemin_parquet(table, annee) if annee is not None else PARQUET / f"{table}.parquet"
    return cible.exists()


def motif(table: str) -> str:
    """Motif de lecture de toutes les saisons d'une table."""
    return str(PARQUET / table / "*.parquet")
