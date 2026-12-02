"""Carga del registro de ligas (config/leagues.toml)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from ffstats.paths import REPO_ROOT

LEAGUES_FILE = REPO_ROOT / "config" / "leagues.toml"


@dataclass(frozen=True)
class League:
    key: str
    name: str
    country: str
    tier: int
    transfermarkt: str | None = None
    api_football: int | None = None
    espn: str | None = None
    understat: str | None = None
    xgtables: str | None = None
    statsbomb: int | None = None


def load_leagues(path: Path = LEAGUES_FILE, max_tier: int | None = None) -> list[League]:
    """Devuelve las ligas del registro, opcionalmente solo hasta un tier."""
    with path.open("rb") as f:
        raw = tomllib.load(f)
    leagues = [League(**entry) for entry in raw["league"]]
    if max_tier is not None:
        leagues = [lg for lg in leagues if lg.tier <= max_tier]
    return leagues
