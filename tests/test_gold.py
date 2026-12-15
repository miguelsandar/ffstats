"""La capa gold se construye aunque falte la foto local de Sportmonks."""

from __future__ import annotations

import pytest

from ffstats import gold

SNAPSHOT = (
    "xgtables/current_players.parquet",
    "crosswalk/sportmonks_players.parquet",
    "crosswalk/sportmonks_clubs.parquet",
)


@pytest.fixture
def calls(tmp_path, monkeypatch):
    monkeypatch.setattr(gold, "DATA_DIR", tmp_path)
    seen: list[tuple[str, ...]] = []
    monkeypatch.setattr(gold, "dbt", lambda *args: seen.append(args) or True)
    return seen


def test_without_snapshot_sportmonks_models_are_skipped(calls):
    gold.build()
    assert calls == [("build", "--exclude", "tag:sportmonks")]


def test_with_snapshot_everything_is_built(tmp_path, calls):
    for name in SNAPSHOT:
        (tmp_path / "silver" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "silver" / name).touch()
    gold.build("dim_player+")
    assert calls == [("build", "--select", "dim_player+")]


def test_failed_build_stops_the_pipeline(monkeypatch, calls):
    monkeypatch.setattr(gold, "dbt", lambda *args: False)
    with pytest.raises(SystemExit):
        gold.build()
