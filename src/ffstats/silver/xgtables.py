"""xGTables (bronze, CSV) → silver (Parquet).

Salida en ``data/silver/xgtables/``:

- ``understat_<tabla>.parquet``: el archivo de Understat (2017/18 a 2025/26)
  unido en una tabla por tipo (players, appearances, shots, fixtures, standings).
- ``current_<tabla>.parquet``: la última instantánea de la temporada en curso,
  con columnas añadidas de competición, temporada y fecha de extracción.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import polars as pl

from ffstats.paths import latest_bronze, silver_dir
from ffstats.sources.xgtables import ARCHIVE_FILES, ARCHIVE_ROOT, CURRENT_FILES


def _read(path: Path) -> pl.DataFrame:
    # infer_schema_length=None: lee todo el fichero antes de decidir tipos,
    # para que una columna que empieza vacía no acabe como texto.
    return pl.read_csv(path, infer_schema_length=None)


def build_archive(bronze_root: Path = ARCHIVE_ROOT, out_dir: Path | None = None) -> dict[str, Path]:
    out_dir = out_dir or silver_dir("xgtables")
    out_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for name in ARCHIVE_FILES:
        files = sorted(bronze_root.glob(f"*/*/{name}"))
        if not files:
            continue
        # diagonal_relaxed: une temporadas aunque alguna tenga columnas de más
        # o tipos algo distintos (p. ej. entero en una y decimal en otra).
        df = pl.concat([_read(f) for f in files], how="diagonal_relaxed")
        path = out_dir / f"understat_{Path(name).stem}.parquet"
        df.write_parquet(path)
        written[Path(name).stem] = path
        print(f"  {path.name}: {df.height:,} filas · {df.width} columnas")
    return written


def build_current(snapshot: Path | None = None, out_dir: Path | None = None) -> dict[str, Path]:
    snapshot = snapshot or latest_bronze("xgtables_current")
    out_dir = out_dir or silver_dir("xgtables")
    out_dir.mkdir(parents=True, exist_ok=True)
    snapshot_date = date.fromisoformat(snapshot.name)
    written = {}
    for name in CURRENT_FILES.values():
        frames = []
        for f in sorted(snapshot.glob(f"*/*/{name}")):
            competition, season = f.parts[-3], int(f.parts[-2])
            frames.append(
                _read(f).with_columns(
                    pl.lit(competition).alias("competition"),
                    pl.lit(season, dtype=pl.Int64).alias("season"),  # mismo tipo que el archivo
                    pl.lit(snapshot_date).alias("snapshot_date"),
                )
            )
        if not frames:
            continue
        df = pl.concat(frames, how="diagonal_relaxed")
        path = out_dir / f"current_{Path(name).stem}.parquet"
        df.write_parquet(path)
        written[Path(name).stem] = path
        print(f"  {path.name}: {df.height:,} filas · {df.width} columnas")
    return written
