"""Capa gold: ejecuta el proyecto dbt de transform/ sobre los Parquet de silver.

dbt crea (o recrea) data/gold/ffstats.duckdb con el esquema en estrella y pasa
todos los tests de calidad de datos. Si algún test falla, el comando falla.
"""

from __future__ import annotations

import os

from ffstats.paths import DATA_DIR, TRANSFORM_DIR, gold_db


def dbt(*args: str) -> bool:
    """Lanza un comando de dbt sobre el proyecto de transform/ y dice si ha ido bien."""
    from dbt.cli.main import dbtRunner  # import diferido: dbt tarda en cargar

    os.environ["FFSTATS_DATA_DIR"] = str(DATA_DIR)
    gold_db()  # DuckDB no crea la carpeta de la base de datos
    project = str(TRANSFORM_DIR)
    result = dbtRunner().invoke([*args, "--project-dir", project, "--profiles-dir", project])
    return result.success


def build(select: str | None = None) -> None:
    """dbt build: seeds, modelos y tests, en orden de dependencias."""
    args = ["build"] + (["--select", select] if select else [])
    if not dbt(*args):
        raise SystemExit("dbt build ha fallado: revisa los errores y tests de arriba.")
