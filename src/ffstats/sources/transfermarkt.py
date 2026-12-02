"""Ingesta de transfermarkt-datasets (dcaribou, licencia CC0) a bronze.

El dataset está congelado desde el 6 de julio de 2026 (ver docs/fase0-fuentes.md),
así que basta con una descarga. Si el autor lo reactiva, volver a ejecutar la
ingesta guarda una instantánea nueva con la fecha del día.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import httpx

from ffstats.net import download
from ffstats.paths import bronze_dir

BASE_URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data"
TABLES = (
    "competitions",
    "clubs",
    "games",
    "players",
    "appearances",
    "player_valuations",
    "transfers",
)


def ingest(client: httpx.Client, day: date | None = None) -> Path:
    root = bronze_dir("transfermarkt", day)
    for table in TABLES:
        name = f"{table}.csv.gz"
        try:
            path = download(client, f"{BASE_URL}/{name}", root / name)
            print(f"  {name}: {path.stat().st_size / 1e6:.1f} MB")
        except httpx.HTTPStatusError as e:
            print(f"  {name}: no disponible ({e.response.status_code}), se omite")
    return root
