import gzip

import duckdb

from ffstats.silver.transfermarkt import build


def test_build_converts_each_csv_gz_to_parquet(tmp_path):
    snapshot = tmp_path / "2026-12-02"
    snapshot.mkdir()
    with gzip.open(snapshot / "players.csv.gz", "wt") as f:
        f.write("player_id,name,market_value_in_eur\n1,Pedri,120000000\n2,Gavi,\n")

    out = build(snapshot=snapshot, out_dir=tmp_path / "silver")

    rows = duckdb.sql(
        f"SELECT player_id, market_value_in_eur FROM '{out['players']}' ORDER BY player_id"
    ).fetchall()
    assert rows == [(1, 120000000), (2, None)]
