from datetime import date

import numpy as np
import polars as pl
import pytest

from ffstats.crosswalk import (
    assign_group,
    match_clubs,
    match_games,
    match_players,
    normalize_name,
    prepare_tm_games,
    prepare_understat_fixtures,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Kylian Mbappe-Lottin", "kylian mbappe lottin"),
        ("Rasmus Højlund", "rasmus hojlund"),
        ("Çağlar Söyüncü", "caglar soyuncu"),
        ("Yusuf Yazıcı", "yusuf yazici"),
        ("  N'Golo  Kanté ", "n golo kante"),
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


def _group(ids, names, minutes, goals, assists):
    return {
        "id": np.array(ids),
        "name": [normalize_name(n) for n in names],
        "minutes": np.array(minutes),
        "goals": np.array(goals),
        "assists": np.array(assists),
    }


def test_assign_group_uses_names_and_minutes():
    u = _group([1, 2], ["Kylian Mbappe-Lottin", "Vinicius Junior"], [90, 80], [1, 0], [0, 1])
    t = _group(
        [10, 20, 30], ["Kylian Mbappé", "Rodrygo", "Vinícius Júnior"], [90, 10, 80], [1, 0, 0],
        [0, 0, 1],
    )  # fmt: skip
    pairs = {(u_id, t_id) for u_id, t_id, _ in assign_group(u, t)}
    assert pairs == {(1, 10), (2, 30)}


def test_assign_group_minutes_break_ties_between_similar_names():
    # Dos "Pau" en el mismo equipo: los minutos deciden quién es quién.
    u = _group([1, 2], ["Pau", "Pau"], [90, 15], [0, 0], [0, 0])
    t = _group([10, 20], ["Pau Cabanes", "Pau Navarro"], [15, 90], [0, 0], [0, 0])
    pairs = {(u_id, t_id) for u_id, t_id, _ in assign_group(u, t)}
    assert pairs == {(1, 20), (2, 10)}


# --- Mini temporada: 2 clubes, ida y vuelta -------------------------------------------------

U_FIXTURES = pl.DataFrame(
    {
        "fixture_id": [100, 101],
        "competition": ["la-liga", "la-liga"],
        "season": [2025, 2025],
        "date": ["2025-09-01", "2026-02-01"],
        "home": ["Real Madrid", "Barcelona"],
        "away": ["Barcelona", "Real Madrid"],
        "score": ["2-1", "0-0"],
    }
)
TM_GAMES = pl.DataFrame(
    {
        "game_id": [9000, 9001],
        "competition_id": ["ES1", "ES1"],
        "season": [2025, 2025],
        "date": [date(2025, 9, 2), date(2026, 2, 1)],  # la ida, un día después (zona horaria)
        "home_club_id": [418, 131],
        "away_club_id": [131, 418],
        "home_club_goals": [2, 0],
        "away_club_goals": [1, 0],
    }
)


def _apps(rows, cols):
    return pl.DataFrame(rows, schema=cols, orient="row")


U_APPS = _apps(
    [
        (100, "h", 7, "Kylian Mbappe-Lottin", 90, 2, 0),
        (100, "a", 8, "Pedri", 90, 0, 1),
        (101, "a", 7, "Kylian Mbappe-Lottin", 90, 0, 0),
        (101, "h", 9, "Pedri", 85, 0, 0),  # mismo Pedri con otro id en Understat
    ],
    ["fixture_id", "side", "player_id", "player", "minutes", "goals", "assists"],
)
TM_APPS = _apps(
    [
        (9000, 418, 342229, "Kylian Mbappé", 90, 2, 0),
        (9000, 131, 683840, "Pedri", 90, 0, 1),
        (9001, 418, 342229, "Kylian Mbappé", 90, 0, 0),
        (9001, 131, 683840, "Pedri", 85, 0, 0),
    ],
    ["game_id", "player_club_id", "player_id", "player_name", "minutes_played", "goals", "assists"],
)


def test_end_to_end_mini_season():
    u_fix = prepare_understat_fixtures(U_FIXTURES, {"la-liga": "ES1"})
    tm_games = prepare_tm_games(TM_GAMES, ["ES1"])

    clubs = match_clubs(u_fix, tm_games)
    assert dict(zip(clubs["name"], clubs["club_id"], strict=True)) == {
        "Real Madrid": 418,
        "Barcelona": 131,
    }

    games = match_games(u_fix, tm_games, clubs)
    assert dict(zip(games["fixture_id"], games["game_id"], strict=True)) == {100: 9000, 101: 9001}

    _, players = match_players(U_APPS, TM_APPS, games)
    by_id = {r["understat_id"]: r for r in players.iter_rows(named=True)}
    assert by_id[7]["tm_id"] == 342229
    assert by_id[7]["confidence"] == 1.0
    # Los dos ids de Pedri en Understat nunca coinciden en un partido: es un duplicado.
    assert by_id[8]["tm_id"] == by_id[9]["tm_id"] == 683840
    assert by_id[8]["status"] == by_id[9]["status"] == "duplicado_understat"
    assert players["accepted"].all()
