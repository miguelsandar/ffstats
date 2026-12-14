"""ESPN (API pública no documentada) → bronze. Temporada en curso.

Dos tipos de descarga:

- **Plantillas** (una petición por equipo y semana): fecha de nacimiento,
  nacionalidad, posición y totales de la temporada en liga de cada jugador.
  Instantánea fechada en ``data/bronze/espn/<AAAA-MM-DD>/<liga>/rosters/``.
- **Partidos**: el calendario de cada mes (``scoreboard_<AAAAMM>.json``, en la misma
  instantánea) y el resumen de cada partido terminado, con titulares, cambios,
  posición en el partido y estadísticas por jugador. Un partido terminado ya no
  cambia, así que su resumen se baja una sola vez a
  ``data/bronze/espn_matches/<liga>/<temporada>/<event_id>.json``.

Es una API sin documentar ni garantías: se usa poco, con pausas, y lo crudo queda
en bronze por si cambia o desaparece.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, timedelta
from pathlib import Path

import httpx

from ffstats.config import League, season_of
from ffstats.net import download_json
from ffstats.paths import DATA_DIR, bronze_dir

SITE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
MATCHES_ROOT = DATA_DIR / "bronze" / "espn_matches"
SEASON_START_MONTH = 8  # las ligas activas empiezan en agosto
SETTLE_DAYS = 1  # margen para que ESPN cierre las estadísticas de un partido


def team_list(teams_json: dict) -> list[dict]:
    """Equipos de la respuesta de /teams (cada uno con id, displayName…)."""
    leagues = teams_json.get("sports", [{}])[0].get("leagues", [{}])
    return [t["team"] for t in leagues[0].get("teams", [])]


def season_months(season: int, today: date) -> list[str]:
    """Meses (AAAAMM) desde el inicio de la temporada hasta hoy, ambos incluidos."""
    months, year, month = [], season, SEASON_START_MONTH
    while (year, month) <= (today.year, today.month):
        months.append(f"{year}{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def finished_events(scoreboard: dict, today: date, settle_days: int = SETTLE_DAYS) -> list[dict]:
    """Partidos terminados hace al menos ``settle_days`` días."""
    cutoff = today - timedelta(days=settle_days)
    out = []
    for ev in scoreboard.get("events", []):
        played_on = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).date()
        if ev["status"]["type"].get("completed") and played_on <= cutoff:
            out.append(ev)
    return out


def ingest_rosters(
    client: httpx.Client, leagues: Iterable[League], day: date | None = None, delay: float = 1.0
) -> Path:
    root = bronze_dir("espn", day)
    for lg in leagues:
        if not lg.espn:
            continue
        base = f"{SITE_URL}/{lg.espn}"
        teams_json = download_json(client, f"{base}/teams", root / lg.key / "teams.json", delay)
        teams = team_list(teams_json)
        for team in teams:
            dest = root / lg.key / "rosters" / f"{team['id']}.json"
            download_json(client, f"{base}/teams/{team['id']}/roster", dest, delay)
        print(f"  {lg.key}: {len(teams)} plantillas")
    return root


def ingest_matches(
    client: httpx.Client,
    leagues: Iterable[League],
    day: date | None = None,
    season: int | None = None,
    delay: float = 1.0,
) -> int:
    day = day or date.today()
    season = season or season_of(day)
    root = bronze_dir("espn", day)
    new = 0
    for lg in leagues:
        if not lg.espn:
            continue
        base = f"{SITE_URL}/{lg.espn}"
        events = []
        for month in season_months(season, day):
            url = f"{base}/scoreboard?dates={month}&limit=200"
            events += finished_events(
                download_json(client, url, root / lg.key / f"scoreboard_{month}.json", delay), day
            )
        folder = MATCHES_ROOT / lg.key / str(season)
        pending = [ev for ev in events if not (folder / f"{ev['id']}.json").exists()]
        for i, ev in enumerate(pending, 1):
            url = f"{base}/summary?event={ev['id']}"
            download_json(client, url, folder / f"{ev['id']}.json", delay)
            if i % 50 == 0:
                print(f"    {lg.key}: {i}/{len(pending)} resúmenes")
        new += len(pending)
        print(f"  {lg.key}: {len(events)} partidos terminados, {len(pending)} nuevos")
    return new


def ingest(
    client: httpx.Client, leagues: Iterable[League], day: date | None = None, delay: float = 1.0
) -> None:
    leagues = list(leagues)
    root = ingest_rosters(client, leagues, day, delay)
    new = ingest_matches(client, leagues, day, delay=delay)
    print(f"ESPN: plantillas en {root}; {new} partidos nuevos en {MATCHES_ROOT}")
