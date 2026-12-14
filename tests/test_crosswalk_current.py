from datetime import date

import polars as pl

from ffstats.crosswalk_current import (
    espn_squads,
    greedy_one_to_one,
    hungarian,
    match_espn_tm,
    match_sportmonks,
)

D1, D2, D3 = date(2002, 11, 25), date(1999, 5, 1), date(2004, 3, 3)


def _people(rows):
    return pl.DataFrame(
        rows,
        schema={
            "espn_player_id": pl.Int64,
            "player_name": pl.String,
            "full_name": pl.String,
            "date_of_birth": pl.Date,
            "citizenship": pl.String,
            "espn_team_id": pl.Int64,
            "league_key": pl.String,
        },
        orient="row",
    )


def _tm(rows):
    return pl.DataFrame(
        rows,
        schema={
            "tm_player_id": pl.Int64,
            "tm_name": pl.String,
            "date_of_birth": pl.Date,
            "tm_citizenship": pl.String,
            "tm_club_id": pl.Int64,
        },
        orient="row",
    )


def test_greedy_one_to_one_never_reuses_an_id():
    pairs = pl.DataFrame({"a": [1, 1, 2], "b": [10, 20, 10], "s": [0.9, 0.8, 0.85]})
    out = greedy_one_to_one(pairs, "a", "b", "s").sort("a")
    assert out.select("a", "b").rows() == [(1, 10)]  # 2 se queda sin pareja: 10 ya está cogido


def test_hungarian_matches_names_one_to_one():
    pairs = hungarian(["Vinicius Junior", "Kylian Mbappe"], ["Mbappé", "Vinícius Júnior"], 0.6)
    assert sorted((i, j) for i, j, _ in pairs) == [(0, 1), (1, 0)]


def test_match_espn_tm_uses_birth_date_name_and_club():
    people = _people(
        [
            # nombre claro y misma fecha
            (1, "Pedri", "Pedro González López", D1, "Spain", 83, "ESP1"),
            # nombre a medias ("Kike" / "Enrique") con misma fecha y mismo club: vale
            (2, "Enrique Salas", "Enrique Salas", D2, "Spain", 243, "ESP1"),
            # nombre a medias, misma fecha, pero otro club: no vale
            (3, "Iker Ortín", "Iker Ortín", D3, "Spain", 243, "ESP1"),
            # sin fecha de nacimiento: respaldo por nombre en el mismo club
            (4, "Fermín López", None, None, None, 83, "ESP1"),
        ]
    )
    tm = _tm(
        [
            (100, "Pedri", D1, "Spain", 131),
            (200, "Kike Salas", D2, "Spain", 368),
            (300, "Iker Muñoz", D3, "Spain", 331),
            (400, "Fermín López", date(2003, 5, 11), "Spain", 131),
            # para que el voto de clubes sepa que el equipo 243 de ESPN es el 368
            (500, "Isaac Romero", date(2000, 5, 18), "Spain", 368),
        ]
    )
    people = pl.concat(
        [people, _people([(5, "Isaac Romero", None, date(2000, 5, 18), "Spain", 243, "ESP1")])]
    )

    teams = pl.DataFrame(
        {
            "espn_team_id": [83, 243],
            "team_name": ["Barcelona", "Sevilla"],
            "slug": ["esp.barcelona", "esp.sevilla"],
            "league_key": ["ESP1", "ESP1"],
        }
    )
    directory = pl.DataFrame(
        {
            "club_id": [131, 368, 999, 331],
            "tm_club_name": ["FC Barcelona", "Sevilla FC", "Barcelona C", "Getafe CF"],
            "mentions": [5000, 4000, 9000, 3000],  # el filial no cuenta aunque aparezca más
        }
    )
    players, clubs = match_espn_tm(people, tm, teams, directory)
    got = dict(players.select("espn_player_id", "tm_player_id").iter_rows())
    method = dict(players.select("espn_player_id", "method").iter_rows())

    assert got[1] == 100 and method[1] == "fecha_y_nombre"
    assert got[2] == 200 and method[2] == "fecha_nombre_club"
    assert got[3] is None and method[3] == "sin_cruce"
    assert got[4] == 400 and method[4] == "nombre_club"
    assert dict(clubs.select("espn_team_id", "tm_club_id").iter_rows()) == {83: 131, 243: 368}
    assert set(clubs["method"]) == {"nombre"}  # con tan pocos votos decide el nombre


def test_match_sportmonks_follows_players_who_changed_club():
    # Sportmonks lista a Woltemade en dos clubes (Newcastle y Juventus). En ESPN su
    # plantilla actual es la de Juventus, pero jugó partidos con Newcastle: no debe
    # emparejarse con otro jugador de Newcastle que se llame parecido (Nick Pope).
    sm = pl.DataFrame(
        {
            "player_id": [10, 10, 11, 12],
            "player": ["Nick Woltemade", "Nick Woltemade", "Nick Pope", "Dusan Vlahovic"],
            "club_id": [1, 2, 1, 2],
            "club": ["Newcastle United", "Juventus", "Newcastle United", "Juventus"],
            "competition": ["epl", "serie-a", "epl", "serie-a"],
        }
    )
    teams = pl.DataFrame(
        {
            "espn_team_id": [361, 111],
            "team_name": ["Newcastle United", "Juventus"],
            "slug": ["eng.newcastle", "ita.juventus"],
            "league_key": ["ENG1", "ITA1"],
        }
    )
    people = _people(
        [
            (100, "Nick Woltemade", None, None, None, 111, "ITA1"),
            (101, "Nick Pope", None, None, None, 361, "ENG1"),
            (102, "Dusan Vlahovic", None, None, None, 111, "ITA1"),
        ]
    )
    matches = pl.DataFrame(
        {
            "espn_player_id": [100],
            "player_name": ["Nick Woltemade"],
            "espn_team_id": [361],
            "league_key": ["ENG1"],
        }
    )
    players, clubs = match_sportmonks(sm, teams, espn_squads(people, matches))

    assert dict(players.select("sm_player_id", "espn_player_id").iter_rows()) == {
        10: 100,
        11: 101,
        12: 102,
    }
    assert dict(clubs.select("sm_club_id", "espn_team_id").iter_rows()) == {1: 361, 2: 111}
