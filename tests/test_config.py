from ffstats.config import load_leagues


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
