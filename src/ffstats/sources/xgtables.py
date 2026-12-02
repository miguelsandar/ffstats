"""Ingesta de xGTables.io a bronze.

Dos bloques con ciclos de vida distintos:

- **Archivo** (datos de Understat, 2017/18 a 2025/26): ya no cambia, así que se
  descarga una sola vez en ``bronze/xgtables_archive/<liga>/<temporada>/``.
- **Temporada en curso** (datos de Sportmonks): cambia cada jornada, así que se
  guarda una instantánea por día en ``bronze/xgtables_current/<fecha>/``.

xGTables invita al uso automatizado siguiendo los enlaces de sus índices JSON.
Aun así se descarga despacio (una petición por segundo) y nunca dos veces lo mismo.
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx

from ffstats.net import download
from ffstats.paths import DATA_DIR, bronze_dir

BASE_URL = "https://www.xgtables.io"
ARCHIVE_FILES = ("players.csv", "appearances.csv", "shots.csv", "fixtures.csv", "standings.csv")
CURRENT_FILES = {
    "players_csv": "players.csv",
    "fixtures_csv": "fixtures.csv",
    "standings_csv": "standings.csv",
}
ARCHIVE_ROOT = DATA_DIR / "bronze" / "xgtables_archive"


@dataclass(frozen=True)
class RemoteFile:
    url: str
    relpath: Path  # ruta relativa dentro de la carpeta bronze


def select_archive_files(index: dict, slugs: Iterable[str]) -> list[RemoteFile]:
    """Del índice del archivo, los CSV de las ligas pedidas."""
    wanted = set(slugs)
    files = []
    for season in index["seasons"]:
        if season["league"] not in wanted:
            continue
        for name in ARCHIVE_FILES:
            rel = season.get("downloads", {}).get(name)
            if rel:
                files.append(
                    RemoteFile(
                        url=f"{BASE_URL}/history/{rel}",
                        relpath=Path(season["league"]) / str(season["season"]) / name,
                    )
                )
    return files


def select_current_files(index: dict, slugs: Iterable[str]) -> list[RemoteFile]:
    """Del índice de la temporada en curso, los CSV de las ligas pedidas."""
    wanted = set(slugs)
    files = []
    for comp in index["competitions"]:
        if comp["slug"] not in wanted:
            continue
        for season in comp["seasons"]:
            for key, name in CURRENT_FILES.items():
                if season.get(key):
                    files.append(
                        RemoteFile(
                            url=BASE_URL + season[key],
                            relpath=Path(comp["slug"]) / str(season["year"]) / name,
                        )
                    )
    return files


def _fetch_all(client: httpx.Client, files: list[RemoteFile], root: Path, delay: float) -> int:
    """Descarga lo que falte. Devuelve cuántos ficheros se han bajado de verdad."""
    fetched = 0
    for i, f in enumerate(files, 1):
        dest = root / f.relpath
        if dest.exists() and dest.stat().st_size > 0:
            continue
        time.sleep(delay)
        download(client, f.url, dest)
        fetched += 1
        print(f"  [{i}/{len(files)}] {f.relpath}")
    return fetched


def ingest_archive(client: httpx.Client, slugs: Iterable[str], delay: float = 1.0) -> Path:
    index = client.get(f"{BASE_URL}/history/index.json").raise_for_status().json()
    ARCHIVE_ROOT.mkdir(parents=True, exist_ok=True)
    (ARCHIVE_ROOT / "index.json").write_text(json.dumps(index, ensure_ascii=False))
    files = select_archive_files(index, slugs)
    n = _fetch_all(client, files, ARCHIVE_ROOT, delay)
    print(f"Archivo: {len(files)} ficheros ({n} nuevos) en {ARCHIVE_ROOT}")
    return ARCHIVE_ROOT


def ingest_current(
    client: httpx.Client, slugs: Iterable[str], day: date | None = None, delay: float = 1.0
) -> Path:
    index = client.get(f"{BASE_URL}/data/index.json").raise_for_status().json()
    root = bronze_dir("xgtables_current", day)
    (root / "index.json").write_text(json.dumps(index, ensure_ascii=False))
    files = select_current_files(index, slugs)
    n = _fetch_all(client, files, root, delay)
    print(f"Temporada en curso: {len(files)} ficheros ({n} nuevos) en {root}")
    return root
