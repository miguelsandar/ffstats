"""Exporta el registro de ligas (config/leagues.toml) a silver.

Así dbt lo lee como una tabla más y el TOML sigue siendo la única fuente de
verdad: no hay que mantener a mano una copia en SQL ni en CSV.
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import polars as pl

from ffstats.config import load_leagues
from ffstats.paths import silver_dir


def build(out_dir: Path | None = None) -> Path:
    out_dir = out_dir or silver_dir("config")
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pl.DataFrame([asdict(lg) for lg in load_leagues()])
    path = out_dir / "leagues.parquet"
    df.write_parquet(path)
    print(f"  {path.name}: {df.height} ligas")
    return path
