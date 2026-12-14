"""Rutas del proyecto y del lago de datos (bronze / silver / gold)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
TRANSFORM_DIR = REPO_ROOT / "transform"  # proyecto dbt (capa gold)


def bronze_dir(source: str, day: date | None = None) -> Path:
    """Carpeta de datos crudos de una fuente para un día de extracción.

    Guardar lo crudo por fecha permite reprocesar el histórico y saber
    exactamente qué se descargó y cuándo.
    """
    day = day or date.today()
    path = DATA_DIR / "bronze" / source / day.isoformat()
    path.mkdir(parents=True, exist_ok=True)
    return path


def silver_dir(source: str) -> Path:
    """Carpeta de datos limpios y tipados (Parquet) de una fuente."""
    path = DATA_DIR / "silver" / source
    path.mkdir(parents=True, exist_ok=True)
    return path


def all_bronze(source: str) -> list[Path]:
    """Todas las carpetas de extracción (por fecha) de una fuente, de la más antigua a la última."""
    return sorted(p for p in (DATA_DIR / "bronze" / source).glob("????-??-??") if p.is_dir())


def latest_bronze(source: str) -> Path:
    """Última carpeta de extracción (por fecha) de una fuente."""
    days = all_bronze(source)
    if not days:
        raise FileNotFoundError(
            f"No hay datos en bronze para '{source}'. Ejecuta antes la ingesta."
        )
    return days[-1]


def gold_db() -> Path:
    """Base de datos DuckDB con el modelo en estrella (la genera dbt)."""
    path = DATA_DIR / "gold" / "ffstats.duckdb"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def spike_dir() -> Path:
    """Carpeta para los resultados de las pruebas de la fase 0."""
    path = DATA_DIR / "fase0"
    path.mkdir(parents=True, exist_ok=True)
    return path
