"""Carga de la configuración: ligas, clubes (nombre y camiseta) y países (config/*.toml)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ffstats.paths import REPO_ROOT

LEAGUES_FILE = REPO_ROOT / "config" / "leagues.toml"
CLUBS_FILE = REPO_ROOT / "config" / "clubs.toml"
COUNTRIES_FILE = REPO_ROOT / "config" / "countries.toml"

KITS = {
    "solid",
    "stripes",
    "hoops",
    "halves",
    "diagonal",
    "sleeves",
    "band",
    "sash",
    "center",
    "cross",
    "chevron",
}

# Ligas que procesa el pipeline: de momento solo las 5 grandes (tier 1).
# El tier 2 (Segunda, Championship, Portugal, Eredivisie, Bélgica) se activa en la fase 6.
ACTIVE_MAX_TIER = 1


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


def season_of(day: date) -> int:
    """Temporada (año de inicio) a la que pertenece una fecha: la 2026/27 va de julio a junio."""
    return day.year if day.month >= 7 else day.year - 1


def active_leagues() -> list[League]:
    """Ligas que procesa el pipeline (hasta ACTIVE_MAX_TIER)."""
    return load_leagues(max_tier=ACTIVE_MAX_TIER)


def load_leagues(path: Path = LEAGUES_FILE, max_tier: int | None = None) -> list[League]:
    """Devuelve las ligas del registro, opcionalmente solo hasta un tier."""
    with path.open("rb") as f:
        raw = tomllib.load(f)
    leagues = [League(**entry) for entry in raw["league"]]
    if max_tier is not None:
        leagues = [lg for lg in leagues if lg.tier <= max_tier]
    return leagues


def load_clubs(path: Path = CLUBS_FILE) -> dict[str, dict]:
    """Nombre en español y camiseta de cada club, por id de Transfermarkt."""
    with path.open("rb") as f:
        return tomllib.load(f)["clubs"]


def load_countries(path: Path = COUNTRIES_FILE) -> dict[str, str]:
    """Nombre del país en la fuente → nombre en español."""
    with path.open("rb") as f:
        return tomllib.load(f)["countries"]
