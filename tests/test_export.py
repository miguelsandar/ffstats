from ffstats.export import (
    club_catalogue,
    display_percentile,
    metric_columns,
    season_record,
    slugify,
)


def test_slugify_removes_accents_and_special_letters():
    assert slugify("Estéban Lepaul") == "esteban-lepaul"
    assert slugify("Martin Ødegaard") == "martin-odegaard"
    assert slugify("N'Golo Kanté") == "n-golo-kante"
    assert slugify("Kenan Yıldız") == "kenan-yildiz"


def test_display_percentile_never_shows_0_or_100():
    assert [display_percentile(p) for p in (0.09, 50.4, 99.9, None)] == [1, 50, 99, None]


def test_metric_columns_follow_the_order_and_leave_gaps():
    cols = metric_columns(["npxg", "save_pct"], {"npxg": (0.45678, 0.4, 97.2, 98.1, 0.791)})
    assert cols == {
        "raw": [0.457, None],
        "adj": [0.4, None],
        "pct": [97, None],
        "pct_league": [98, None],
        "rel": [0.79, None],
    }


def test_season_record_works_without_metrics():
    row = {
        "season": 2025,
        "club_id": 3911,
        "club_ids": [3911],
        "league_key": "FRA1",
        "position_group": None,
        "age_at_season_start": None,
        "matches": 1,
        "starts": 0,
        "minutes": 2,
        "goals": 0.0,
        "assists": 0.0,
        "market_value_eur": None,
    }
    record = season_record(row, ["npxg"], {})
    assert record["club"] == "3911" and record["clubs"] == ["3911"]
    assert record["minutes"] == 2 and record["pct"] == [None] and record["value"] is None


def test_unknown_club_gets_a_neutral_kit(capsys):
    clubs = club_catalogue({"131": "Barcelona", "999999": "Recién Ascendido"})
    assert clubs["131"]["kit"] == "stripes"
    assert clubs["999999"] == {
        "name": "Recién Ascendido",
        "kit": "solid",
        "colors": ["#8A938C", "#FFFFFF"],
    }
    assert "Recién Ascendido" in capsys.readouterr().out
