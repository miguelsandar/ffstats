import json
from datetime import date

import polars as pl

from ffstats.silver.espn import build, clock_minute, parse_roster, parse_summary

ROSTER = {
    "team": {"id": "83", "displayName": "Barcelona"},
    "season": {"year": 2026},
    "athletes": [
        {
            "id": "362151",
            "displayName": "Pedri",
            "fullName": "Pedro González López",
            "dateOfBirth": "2002-11-25T08:00Z",
            "citizenship": "Spain",
            "position": {"name": "Midfielder", "abbreviation": "M"},
            "statistics": {
                "splits": {
                    "categories": [
                        {"name": "general", "stats": [{"name": "appearances", "value": 14.0}]},
                        {"name": "offensive", "stats": [{"name": "totalGoals", "value": 3.0}]},
                    ]
                }
            },
        },
        {"id": "1", "displayName": "Canterano", "position": {"name": "Forward"}},
    ],
}
TEAMS = {"sports": [{"leagues": [{"teams": [{"team": {"id": "83", "displayName": "Barcelona"}}]}]}]}


def test_parse_roster_flattens_stats_and_dates():
    rows = parse_roster(ROSTER, "ESP1", date(2026, 12, 9))

    pedri, kid = rows
    assert pedri["espn_player_id"] == 362151
    assert pedri["date_of_birth"] == date(2002, 11, 25)
    assert pedri["appearances"] == 14.0 and pedri["goals"] == 3.0
    assert pedri["assists"] is None  # ESPN no la trae: nulo, no cero
    assert pedri["espn_team_id"] == 83 and pedri["season"] == 2026
    # Un jugador sin estadísticas ni fecha de nacimiento no rompe nada
    assert kid["date_of_birth"] is None and kid["appearances"] is None


def test_build_writes_players_and_teams_for_every_snapshot(tmp_path):
    for day in ("2026-12-02", "2026-12-09"):
        league = tmp_path / "bronze" / day / "ESP1"
        (league / "rosters").mkdir(parents=True)
        (league / "teams.json").write_text(json.dumps(TEAMS))
        (league / "rosters" / "83.json").write_text(json.dumps(ROSTER))

    snaps = sorted((tmp_path / "bronze").iterdir())
    matches = tmp_path / "matches" / "ESP1" / "2026"
    matches.mkdir(parents=True)
    (matches / "401882781.json").write_text(json.dumps(SUMMARY))
    out = build(snapshots=snaps, matches_root=tmp_path / "matches", out_dir=tmp_path / "silver")
    players = pl.read_parquet(out["players"])
    teams = pl.read_parquet(out["teams"])

    assert players.height == 4 and teams.height == 2
    assert players["snapshot_date"].n_unique() == 2
    assert players.schema["appearances"] == pl.Float64
    assert pl.read_parquet(out["matches"]).height == 1
    assert pl.read_parquet(out["player_matches"])["minutes"].sum() == 193


def _entry(pid, starter=False, sub_in=False, sub_out=False, plays=(), pos="SUB"):
    return {
        "athlete": {"id": str(pid), "displayName": f"P{pid}"},
        "starter": starter,
        "subbedIn": sub_in,
        "subbedOut": sub_out,
        "position": {"abbreviation": pos},
        "formationPlace": "0",
        "plays": [
            {"clock": {"displayValue": clock}, "substitution": kind == "S", "redCard": kind == "R"}
            for clock, kind in plays
        ],
        "stats": [{"name": "totalGoals", "value": 1.0}] if pid == 1 else [],
    }


SUMMARY = {
    "header": {
        "id": "401882781",
        "season": {"year": 2026},
        "competitions": [
            {
                "date": "2026-12-06T13:00Z",
                "status": {"type": {"name": "STATUS_FULL_TIME"}},
                "competitors": [
                    {
                        "homeAway": "home",
                        "score": "2",
                        "team": {"id": "97", "displayName": "Osasuna"},
                    },
                    {
                        "homeAway": "away",
                        "score": "0",
                        "team": {"id": "3751", "displayName": "Elche"},
                    },
                ],
            }
        ],
    },
    "rosters": [
        {
            "team": {"id": "97"},
            "homeAway": "home",
            "formation": "4-2-3-1",
            "roster": [
                _entry(1, starter=True, pos="F"),  # juega todo
                _entry(2, starter=True, sub_out=True, plays=[("45'", "S")], pos="LM"),
                _entry(3, sub_in=True, plays=[("45'", "S")]),
                _entry(4, sub_in=True, plays=[("73'", "S"), ("85'", "R")]),  # entra y ve roja
                _entry(5, sub_in=True, plays=[("90'+3'", "S")]),  # entra en el añadido
                _entry(6),  # no juega
            ],
        }
    ],
}


def test_clock_minute_ignores_added_time():
    assert clock_minute("86'") == 86
    assert clock_minute("45'+2'") == 45
    assert clock_minute("90'+3'") == 90
    assert clock_minute(None) is None


def test_parse_summary_computes_minutes():
    match, rows = parse_summary(SUMMARY, "ESP1")
    minutes = {r["espn_player_id"]: r["minutes"] for r in rows}

    assert match["event_id"] == 401882781 and match["home_goals"] == 2 and match["away_goals"] == 0
    assert match["match_date"] == date(2026, 12, 6) and match["season"] == 2026
    assert minutes == {1: 90, 2: 45, 3: 45, 4: 12, 5: 1, 6: 0}
    assert rows[0]["goals"] == 1.0 and rows[0]["position_abbr"] == "F"
    assert rows[0]["formation"] == "4-2-3-1"  # LM es doble pivote en un 4-2-3-1
    assert rows[0]["side"] == "h"
