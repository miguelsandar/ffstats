"""Gold → ficheros JSON para la web (estática: no consulta ninguna base de datos).

Salida en ``data/web/``:

- ``meta.json``: temporadas, ligas, posiciones, clubes (nombre y camiseta) y catálogo de
  métricas con sus textos.
- ``players_<temporada>.json``: todos los jugadores de una temporada, para el buscador, el
  comparador y la dispersión.
- ``players/<id>.json``: la ficha de cada jugador, con todas sus temporadas y la evolución
  de su valor de mercado.

Las métricas van en listas paralelas en el orden de ``metrics``: ``raw`` (tasa observada),
``adj`` (contraída, la que ordena los rankings), ``pct`` (percentil en las 5 ligas),
``pct_league`` (en su liga) y ``rel`` (fiabilidad de 0 a 1). Un hueco es ``null``: la
métrica no existe en esa posición o el jugador no llega a los minutos del percentil.
"""

from __future__ import annotations

import json
import re
import shutil
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import duckdb

from ffstats.config import load_clubs, load_countries
from ffstats.paths import DATA_DIR, gold_db

WEB_DIR = DATA_DIR / "web"
POSITIONS = {
    "POR": "Porteros",
    "DFC": "Centrales",
    "LAT": "Laterales",
    "MC": "Centrocampistas",
    "EXT": "Extremos",
    "DC": "Delanteros",
}
NEUTRAL_KIT = {"kit": "solid", "colors": ["#8A938C", "#FFFFFF"]}
CREDITS = {
    "understat": "Understat, vía xGTables.io",
    "espn": "ESPN",
}
EXTRA_LETTERS = str.maketrans({"ø": "o", "đ": "d", "ł": "l", "ı": "i", "ß": "ss", "æ": "ae"})


def slugify(name: str) -> str:
    """Nombre para la URL: "Estéban Lepaul" → "esteban-lepaul"."""
    plain = unicodedata.normalize("NFKD", name.lower().translate(EXTRA_LETTERS))
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def display_percentile(p: float | None) -> int | None:
    """Percentil entero entre 1 y 99: nadie es "mejor que el 100 %", él incluido."""
    return None if p is None else min(99, max(1, round(p)))


def rounded(x: float | None, digits: int = 3) -> float | None:
    return None if x is None else round(x, digits)


def metric_columns(metrics: list[str], values: dict[str, tuple]) -> dict[str, list]:
    """Listas paralelas a ``metrics``. ``values``: métrica → (raw, adj, pct, pct_league, rel)."""
    empty = (None,) * 5
    raw, adj, pct, pct_league, rel = zip(*(values.get(m, empty) for m in metrics), strict=True)
    return {
        "raw": [rounded(x) for x in raw],
        "adj": [rounded(x) for x in adj],
        "pct": [display_percentile(x) for x in pct],
        "pct_league": [display_percentile(x) for x in pct_league],
        "rel": [rounded(x, 2) for x in rel],
    }


def _rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict[str, Any]]:
    cur = con.execute(sql)
    names = [c[0] for c in cur.description]
    return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]


def _write(path: Path, data: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=str)
    path.write_text(text, encoding="utf-8")
    return len(text.encode())


def club_catalogue(names: dict[str, str]) -> dict[str, dict]:
    """Nombre en español y camiseta de cada club. Un club nuevo no rompe la exportación:
    sale con el nombre de la fuente y camiseta gris, y se avisa."""
    known = load_clubs()
    missing = sorted(names.keys() - known.keys())
    if missing:
        print("  ⚠ Sin camiseta en config/clubs.toml:", ", ".join(names[c] for c in missing))
    return {c: known.get(c, {"name": name, **NEUTRAL_KIT}) for c, name in names.items()}


def season_record(row: dict[str, Any], metrics: list[str], values: dict[str, tuple]) -> dict:
    """Lo que cambia de una temporada a otra: club, edad, totales y métricas."""
    return {
        "season": row["season"],
        "club": str(row["club_id"]),
        "clubs": [str(c) for c in row["club_ids"]],
        "league": row["league_key"],
        "pos": row["position_group"],
        "age": row["age_at_season_start"],
        "matches": row["matches"],
        "starts": row["starts"],
        "minutes": int(row["minutes"]),
        "goals": int(row["goals"]),
        "assists": int(row["assists"]),
        "value": row["market_value_eur"],
        **metric_columns(metrics, values),
    }


def build(out_dir: Path = WEB_DIR) -> None:
    with duckdb.connect(str(gold_db()), read_only=True) as con:
        seasons = _rows(
            con,
            """
            select s.season, s.season_label as label, s.is_reference, s.is_current,
                any_value(a.stats_source) as source, max(a.last_match_on) as last_match
            from gold.dim_season as s inner join gold.agg_player_season as a using (season)
            group by all order by s.season
            """,
        )
        catalogue = _rows(con, "select * from staging.metrics order by sort_order")
        leagues = _rows(
            con, "select league_key as key, league_name as name from gold.dim_league where tier = 1"
        )
        seasons_played = _rows(
            con, "select * from gold.mart_player_season order by season, player_key"
        )
        club_names = {
            str(c): n
            for c, n in con.execute(
                "select distinct c.club_id, c.club_name from gold.dim_club as c "
                "inner join gold.fct_player_season as f using (club_id) order by c.club_id"
            ).fetchall()
        }
        history = _rows(
            con,
            "select player_key, valid_from, market_value_eur from gold.dim_player_history "
            "where market_value_eur is not null order by player_key, valid_from",
        )
        values: dict[tuple[str, int], dict[str, tuple]] = defaultdict(dict)
        for key, season, metric, *numbers in con.execute(
            "select player_key, season, metric_key, value_raw, value_shrunk, percentile, "
            "percentile_league, credibility from gold.fct_player_season_metric"
        ).fetchall():
            values[(key, season)][metric] = tuple(numbers)

    source_of = {s["season"]: s["source"] for s in seasons}
    metrics_of = {
        source: [m["metric_key"] for m in catalogue if m["source"] in (source, "ambas")]
        for source in CREDITS
    }
    web_seasons = [s["season"] for s in seasons if s["is_reference"] or s["is_current"]]

    shutil.rmtree(out_dir / "players", ignore_errors=True)  # que no queden fichas antiguas
    meta = {
        "generated_on": date.today(),
        "seasons": [
            {**s, "credit": CREDITS[s["source"]], "metrics": metrics_of[s["source"]]}
            for s in seasons
        ],
        "web_seasons": web_seasons,
        "leagues": leagues,
        "positions": POSITIONS,
        "clubs": club_catalogue(club_names),
        "metrics": {
            m["metric_key"]: {
                k: m[k] for k in ("label", "description", "category", "scope", "decimals")
            }
            | {"lower_is_better": m["lower_is_better"]}
            for m in catalogue
        },
    }
    _write(out_dir / "meta.json", meta)

    countries = load_countries()
    untranslated = {r["nationality"] for r in seasons_played} - countries.keys() - {None}
    if untranslated:
        print("  ⚠ Sin traducir en config/countries.toml:", ", ".join(sorted(untranslated)))

    by_player: dict[str, list[dict]] = defaultdict(list)
    for row in seasons_played:
        row["nationality"] = countries.get(row["nationality"], row["nationality"])
        by_player[row["player_key"]].append(row)
    value_history: dict[str, list] = defaultdict(list)
    for h in history:
        value_history[h["player_key"]].append([h["valid_from"], h["market_value_eur"]])

    for season in web_seasons:
        metrics = metrics_of[source_of[season]]
        players = [
            {
                "id": row["player_key"],
                "slug": slugify(row["player_name"]),
                "name": row["player_name"],
                "nat": row["nationality"],
                **season_record(row, metrics, values[(row["player_key"], season)]),
            }
            for row in seasons_played
            if row["season"] == season
        ]
        size = _write(
            out_dir / f"players_{season}.json",
            {"season": season, "metrics": metrics, "players": players},
        )
        print(f"  players_{season}.json: {len(players):,} jugadores · {size / 1e6:.1f} MB")

    total = 0
    in_web = {r["player_key"] for r in seasons_played if r["season"] in web_seasons}
    for key in in_web:
        rows = by_player[key]
        last = rows[-1]
        total += _write(
            out_dir / "players" / f"{key}.json",
            {
                "id": key,
                "slug": slugify(last["player_name"]),
                "name": last["player_name"],
                "born": last["date_of_birth"],
                "nat": last["nationality"],
                "foot": last["foot"],
                "height": last["height_cm"],
                "seasons": [
                    season_record(r, metrics_of[r["stats_source"]], values[(key, r["season"])])
                    for r in rows
                ],
                "value_history": value_history[key],
            },
        )
    print(f"  players/: {len(in_web):,} fichas · {total / 1e6:.1f} MB en total")
