"""ESPN (bronze, JSON de plantillas) → silver (Parquet).

Salida en ``data/silver/espn/``:

- ``players.parquet``: jugador, equipo e instantánea semanal, con datos personales y
  los totales de la temporada en liga (nulos si ESPN no tiene estadísticas suyas).
- ``teams.parquet``: equipo e instantánea.
- ``matches.parquet``: un partido terminado por fila, con el marcador.
- ``player_matches.parquet``: jugador convocado y partido, con titularidad, cambios,
  posición en el partido, minutos calculados y estadísticas.

Minutos: un titular juega desde el 0 hasta su cambio, su roja o el 90; un suplente,
desde su entrada. El tiempo añadido no cuenta (un cambio en el 90'+3' vale 90), que
es el criterio habitual; quien entra juega al menos 1 minuto.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path

import polars as pl

from ffstats.paths import all_bronze, silver_dir
from ffstats.sources.espn import MATCHES_ROOT, team_list

# nombre en ESPN → columna en silver
STATS = {
    "appearances": "appearances",
    "subIns": "sub_ins",
    "totalGoals": "goals",
    "goalAssists": "assists",
    "totalShots": "shots",
    "shotsOnTarget": "shots_on_target",
    "foulsCommitted": "fouls_committed",
    "foulsSuffered": "fouls_suffered",
    "offsides": "offsides",
    "ownGoals": "own_goals",
    "yellowCards": "yellow_cards",
    "redCards": "red_cards",
    "saves": "saves",
    "goalsConceded": "goals_conceded",
    "shotsFaced": "shots_faced",
}

PLAYER_SCHEMA = {
    "espn_player_id": pl.Int64,
    "player_name": pl.String,
    "full_name": pl.String,
    "first_name": pl.String,
    "last_name": pl.String,
    "date_of_birth": pl.Date,
    "citizenship": pl.String,
    "position": pl.String,
    "position_abbr": pl.String,
    "jersey": pl.String,
    "espn_team_id": pl.Int64,
    "team_name": pl.String,
    "season": pl.Int64,
    "league_key": pl.String,
    "snapshot_date": pl.Date,
    **{col: pl.Float64 for col in STATS.values()},
}


MATCH_SCHEMA = {
    "event_id": pl.Int64,
    "league_key": pl.String,
    "season": pl.Int64,
    "match_date": pl.Date,
    "status": pl.String,
    "home_team_id": pl.Int64,
    "home_team_name": pl.String,
    "away_team_id": pl.Int64,
    "away_team_name": pl.String,
    "home_goals": pl.Int64,
    "away_goals": pl.Int64,
}

PLAYER_MATCH_SCHEMA = {
    "event_id": pl.Int64,
    "league_key": pl.String,
    "season": pl.Int64,
    "match_date": pl.Date,
    "espn_team_id": pl.Int64,
    "side": pl.String,
    "espn_player_id": pl.Int64,
    "player_name": pl.String,
    "starter": pl.Boolean,
    "subbed_in": pl.Boolean,
    "subbed_out": pl.Boolean,
    "formation": pl.String,
    "position_abbr": pl.String,
    "formation_place": pl.Int64,
    "minute_on": pl.Int64,
    "minute_off": pl.Int64,
    "minutes": pl.Int64,
    **{col: pl.Float64 for col in STATS.values()},
}

FULL_MATCH = 90


def clock_minute(display: str | None) -> int | None:
    """Minuto de un evento sin el añadido: "86'" → 86, "45'+2'" → 45, "90'+3'" → 90."""
    m = re.match(r"\s*(\d+)", display or "")
    return min(int(m.group(1)), FULL_MATCH) if m else None


def player_minutes(entry: dict) -> tuple[int | None, int | None, int]:
    """(minuto de entrada, minuto de salida, minutos jugados) de un convocado."""
    plays = entry.get("plays") or []
    subs = sorted(
        m
        for p in plays
        if p.get("substitution")
        and (m := clock_minute(p.get("clock", {}).get("displayValue"))) is not None
    )
    reds = [
        m
        for p in plays
        if p.get("redCard")
        and (m := clock_minute(p.get("clock", {}).get("displayValue"))) is not None
    ]
    if entry.get("starter"):
        on, later_subs = 0, subs
    elif entry.get("subbedIn") and subs:
        on, later_subs = subs[0], subs[1:]
    else:
        return None, None, 0  # no jugó (o ESPN no dice cuándo entró)
    off = FULL_MATCH
    if entry.get("subbedOut") and later_subs:
        off = later_subs[0]
    if reds:
        off = min(off, min(reds))
    return on, off, max(off - on, 1)


def _match_stats(entry: dict) -> dict[str, float | None]:
    values = {col: None for col in STATS.values()}
    for stat in entry.get("stats") or []:
        if stat.get("name") in STATS:
            values[STATS[stat["name"]]] = stat.get("value")
    return values


def _date(iso: str) -> date:
    return date.fromisoformat(iso[:10])


def parse_summary(summary: dict, league_key: str) -> tuple[dict, list[dict]]:
    """Un resumen de partido → (fila del partido, filas de jugador y partido)."""
    header = summary["header"]
    comp = header["competitions"][0]
    event_id, season, day = (
        int(header["id"]),
        header.get("season", {}).get("year"),
        _date(comp["date"]),
    )
    sides = {c["homeAway"]: c for c in comp["competitors"]}
    match = {
        "event_id": event_id,
        "league_key": league_key,
        "season": season,
        "match_date": day,
        "status": comp["status"]["type"]["name"],
        **{
            f"{side}_{field}": value
            for side in ("home", "away")
            for field, value in (
                ("team_id", int(sides[side]["team"]["id"])),
                ("team_name", sides[side]["team"]["displayName"]),
                ("goals", int(sides[side]["score"]) if sides[side].get("score") else None),
            )
        },
    }
    players = []
    for roster in summary.get("rosters", []):
        for entry in roster.get("roster", []):
            on, off, minutes = player_minutes(entry)
            place = entry.get("formationPlace")
            players.append(
                {
                    "event_id": event_id,
                    "league_key": league_key,
                    "season": season,
                    "match_date": day,
                    "espn_team_id": int(roster["team"]["id"]),
                    "side": "h" if roster.get("homeAway") == "home" else "a",
                    "espn_player_id": int(entry["athlete"]["id"]),
                    "player_name": entry["athlete"].get("displayName"),
                    "starter": bool(entry.get("starter")),
                    "subbed_in": bool(entry.get("subbedIn")),
                    "subbed_out": bool(entry.get("subbedOut")),
                    "formation": roster.get("formation"),
                    "position_abbr": (entry.get("position") or {}).get("abbreviation"),
                    "formation_place": int(place) if place not in (None, "") else None,
                    "minute_on": on,
                    "minute_off": off,
                    "minutes": minutes,
                    **_match_stats(entry),
                }
            )
    return match, players


def _stats(athlete: dict) -> dict[str, float | None]:
    values = {col: None for col in STATS.values()}
    for cat in (athlete.get("statistics") or {}).get("splits", {}).get("categories", []):
        for stat in cat.get("stats", []):
            if stat.get("name") in STATS:
                values[STATS[stat["name"]]] = stat.get("value")
    return values


def parse_roster(roster: dict, league_key: str, snapshot_date: date) -> list[dict]:
    team, season = roster.get("team", {}), roster.get("season", {})
    rows = []
    for a in roster.get("athletes", []):
        dob = a.get("dateOfBirth")
        position = a.get("position") or {}
        rows.append(
            {
                "espn_player_id": int(a["id"]),
                "player_name": a.get("displayName"),
                "full_name": a.get("fullName"),
                "first_name": a.get("firstName"),
                "last_name": a.get("lastName"),
                # ESPN guarda la fecha a las 08:00 UTC: la parte de fecha es la buena
                "date_of_birth": date.fromisoformat(dob[:10]) if dob else None,
                "citizenship": a.get("citizenship"),
                "position": position.get("name"),
                "position_abbr": position.get("abbreviation"),
                "jersey": a.get("jersey"),
                "espn_team_id": int(team["id"]) if team.get("id") else None,
                "team_name": team.get("displayName"),
                "season": season.get("year"),
                "league_key": league_key,
                "snapshot_date": snapshot_date,
                **_stats(a),
            }
        )
    return rows


def build(
    snapshots: Iterable[Path] | None = None,
    matches_root: Path = MATCHES_ROOT,
    out_dir: Path | None = None,
) -> dict[str, Path]:
    snapshots = list(snapshots) if snapshots is not None else all_bronze("espn")
    out_dir = out_dir or silver_dir("espn")
    out_dir.mkdir(parents=True, exist_ok=True)
    players, teams = [], []
    for snap in snapshots:
        day = date.fromisoformat(snap.name)
        for league_dir in sorted(p for p in snap.iterdir() if p.is_dir()):
            for t in team_list(json.loads((league_dir / "teams.json").read_text())):
                teams.append(
                    {
                        "espn_team_id": int(t["id"]),
                        "team_name": t.get("displayName"),
                        "short_name": t.get("shortDisplayName"),
                        "abbreviation": t.get("abbreviation"),
                        "slug": t.get("slug"),
                        "league_key": league_dir.name,
                        "snapshot_date": day,
                    }
                )
            for f in sorted((league_dir / "rosters").glob("*.json")):
                players += parse_roster(json.loads(f.read_text()), league_dir.name, day)

    matches, player_matches = [], []
    for f in sorted(matches_root.glob("*/*/*.json")):
        match, rows = parse_summary(json.loads(f.read_text()), league_key=f.parts[-3])
        matches.append(match)
        player_matches += rows

    tables = (
        ("players", players, PLAYER_SCHEMA),
        ("teams", teams, None),
        ("matches", matches, MATCH_SCHEMA),
        ("player_matches", player_matches, PLAYER_MATCH_SCHEMA),
    )
    written = {}
    for name, rows, schema in tables:
        df = pl.DataFrame(rows, schema=schema)
        path = out_dir / f"{name}.parquet"
        df.write_parquet(path)
        written[name] = path
        print(f"  {path.name}: {df.height:,} filas")
    return written
