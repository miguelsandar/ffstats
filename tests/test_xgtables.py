from datetime import date
from pathlib import Path

import polars as pl

from ffstats.silver.xgtables import build_archive, build_current
from ffstats.sources.xgtables import BASE_URL, select_archive_files, select_current_files

HISTORY_INDEX = {
    "seasons": [
        {
            "league": "la-liga",
            "season": 2024,
            "downloads": {"players.csv": "la-liga/2024/players.csv", "details.zip": "x.zip"},
        },
        {"league": "rfpl", "season": 2024, "downloads": {"players.csv": "rfpl/2024/players.csv"}},
    ]
}

CURRENT_INDEX = {
    "competitions": [
        {
            "slug": "la-liga",
            "seasons": [{"year": 2026, "players_csv": "/data/v1/la-liga/2026/players.csv"}],
        },
        {
            "slug": "ucl",
            "seasons": [{"year": 2026, "players_csv": "/data/v1/ucl/2026/players.csv"}],
        },
    ]
}


def test_archive_selection_keeps_only_requested_leagues_and_csvs():
    files = select_archive_files(HISTORY_INDEX, ["la-liga"])
    assert [f.url for f in files] == [f"{BASE_URL}/history/la-liga/2024/players.csv"]
    assert files[0].relpath == Path("la-liga/2024/players.csv")


def test_current_selection_skips_other_competitions():
    files = select_current_files(CURRENT_INDEX, ["la-liga"])
    assert [f.url for f in files] == [f"{BASE_URL}/data/v1/la-liga/2026/players.csv"]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_build_archive_unions_seasons_with_different_columns(tmp_path):
    bronze = tmp_path / "bronze"
    _write(bronze / "la-liga/2024/players.csv", "season,player,xg\n2024,A,1\n2024,B,2\n")
    # La temporada siguiente trae una columna nueva y xG con decimales.
    _write(bronze / "la-liga/2025/players.csv", "season,player,xg,xa\n2025,A,1.5,0.3\n")

    out = build_archive(bronze_root=bronze, out_dir=tmp_path / "silver")
    df = pl.read_parquet(out["players"])

    assert df.height == 3
    assert set(df.columns) == {"season", "player", "xg", "xa"}
    assert df["xg"].dtype == pl.Float64
    assert df.filter(pl.col("season") == 2024)["xa"].null_count() == 2


def test_build_current_adds_competition_season_and_snapshot(tmp_path):
    snapshot = tmp_path / "2026-12-02"
    _write(snapshot / "la-liga/2026/players.csv", "player_id,player,xg\n1,A,0.5\n")
    _write(snapshot / "epl/2026/players.csv", "player_id,player,xg\n2,B,0.7\n")

    out = build_current(snapshots=[snapshot], out_dir=tmp_path / "silver")
    df = pl.read_parquet(out["players"]).sort("player_id")

    assert df["competition"].to_list() == ["la-liga", "epl"]
    assert df["season"].to_list() == [2026, 2026]
    assert df["snapshot_date"].to_list() == [date(2026, 12, 2)] * 2


def test_build_current_keeps_every_snapshot(tmp_path):
    for day, xg in (("2026-12-02", "0.5"), ("2026-12-09", "0.9")):
        _write(tmp_path / day / "la-liga/2026/players.csv", f"player_id,player,xg\n1,A,{xg}\n")

    out = build_current(
        snapshots=[tmp_path / "2026-12-02", tmp_path / "2026-12-09"], out_dir=tmp_path / "silver"
    )
    df = pl.read_parquet(out["players"]).sort("snapshot_date")

    assert df["snapshot_date"].to_list() == [date(2026, 12, 2), date(2026, 12, 9)]
    assert df["xg"].to_list() == [0.5, 0.9]
