"""Transfermarkt (bronze, CSV comprimido) → silver (Parquet).

Aquí se usa DuckDB en vez de Polars: su lector de CSV detecta solo el formato,
descomprime sobre la marcha y escribe Parquet sin cargar todo en memoria.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from ffstats.paths import latest_bronze, silver_dir


def build(snapshot: Path | None = None, out_dir: Path | None = None) -> dict[str, Path]:
    snapshot = snapshot or latest_bronze("transfermarkt")
    out_dir = out_dir or silver_dir("transfermarkt")
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    written = {}
    for src in sorted(snapshot.glob("*.csv.gz")):
        table = src.name.removesuffix(".csv.gz")
        dest = out_dir / f"{table}.parquet"
        con.execute(
            "COPY (SELECT * FROM read_csv_auto(?, sample_size = -1)) TO "
            f"'{dest}' (FORMAT parquet, COMPRESSION zstd)",
            [str(src)],
        )
        rows = con.execute("SELECT count(*) FROM read_parquet(?)", [str(dest)]).fetchone()[0]
        written[table] = dest
        print(f"  {dest.name}: {rows:,} filas")
    return written
