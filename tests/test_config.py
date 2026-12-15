import re

from ffstats.config import KITS, load_clubs, load_countries, load_leagues


def test_keys_are_unique():
    keys = [lg.key for lg in load_leagues()]
    assert len(keys) == len(set(keys))


def test_mvp_has_the_big_five():
    tier1 = {lg.key for lg in load_leagues(max_tier=1)}
    assert tier1 == {"ESP1", "ENG1", "ITA1", "GER1", "FRA1"}


def test_every_league_has_a_current_season_source():
    # Toda liga necesita al menos una fuente con datos de la temporada en curso.
    for lg in load_leagues():
        assert lg.api_football or lg.espn, lg.key


def test_source_ids_are_unique_per_source():
    leagues = load_leagues()
    for field in ("transfermarkt", "api_football", "espn", "understat", "statsbomb"):
        ids = [getattr(lg, field) for lg in leagues if getattr(lg, field) is not None]
        assert len(ids) == len(set(ids)), field


def test_every_club_has_a_drawable_kit():
    for club_id, club in load_clubs().items():
        assert club_id.isdigit() and club["name"]
        assert club["kit"] in KITS
        assert len(club["colors"]) == (3 if club["kit"] == "center" else 2)
        assert all(re.fullmatch(r"#[0-9A-F]{6}", color) for color in club["colors"])


def test_club_names_are_unique():
    names = [club["name"] for club in load_clubs().values()]
    assert len(names) == len(set(names))


def test_countries_are_translated():
    countries = load_countries()
    assert countries["Spain"] == "España" and countries["Korea, South"] == "Corea del Sur"
    assert all(countries.values())
