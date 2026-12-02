"""Fase 0 · Transfermarkt datasets (dcaribou/transfermarkt-datasets).

Comprueba qué ligas cubre y hasta qué fecha llegan los datos. Descarga a
bronze solo los ficheros pequeños necesarios (unos 10 MB en total).

Uso: uv run python scripts/spikes/spike_transfermarkt.py
"""

import duckdb
from _common import save_result, table

from ffstats.config import load_leagues
from ffstats.net import download, make_client
from ffstats.paths import bronze_dir

BASE_URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data"
FILES = ["competitions.csv.gz", "clubs.csv.gz", "games.csv.gz", "players.csv.gz"]


def main() -> None:
    dest = bronze_dir("transfermarkt")
    with make_client() as client:
        paths = {f: download(client, f"{BASE_URL}/{f}", dest / f) for f in FILES}

    con = duckdb.connect()
    for name, path in paths.items():
        con.execute(f"CREATE VIEW {name.split('.')[0]} AS SELECT * FROM read_csv_auto('{path}')")

    rows = []
    for lg in load_leagues():
        row = {"liga": lg.key, "codigo_tm": lg.transfermarkt or "—"}
        if lg.transfermarkt:
            found = con.execute(
                "SELECT count(*) FROM competitions WHERE competition_id = ?", [lg.transfermarkt]
            ).fetchone()[0]
            games = con.execute(
                """SELECT count(*), max(season), max(date)
                   FROM games WHERE competition_id = ?""",
                [lg.transfermarkt],
            ).fetchone()
            players = con.execute(
                """SELECT count(*) FILTER (WHERE last_season >= 2025),
                          count(*) FILTER (WHERE last_season >= 2026)
                   FROM players WHERE current_club_domestic_competition_id = ?""",
                [lg.transfermarkt],
            ).fetchone()
            row |= {
                "en_dataset": bool(found),
                "partidos": games[0],
                "ultima_temporada": games[1],
                "ultimo_partido": games[2],
                "jugadores_2025": players[0],
                "jugadores_2026": players[1],
            }
        else:
            row["en_dataset"] = False
        rows.append(row)

    print("## Cobertura de Transfermarkt datasets\n")
    table(
        rows,
        [
            "liga",
            "codigo_tm",
            "en_dataset",
            "partidos",
            "ultima_temporada",
            "ultimo_partido",
            "jugadores_2025",
            "jugadores_2026",
        ],
    )
    save_result("transfermarkt", {"leagues": rows})


if __name__ == "__main__":
    main()
