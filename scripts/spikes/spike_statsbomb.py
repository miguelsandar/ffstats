"""Fase 0 · StatsBomb Open Data: tamaño real del laboratorio de eventos.

Usa la API de GitHub para listar los ficheros del repositorio (sin
descargarlos) y estima el volumen. Descarga competitions.json y un par de
partidos de muestra para contar eventos por partido.

Uso: uv run python scripts/spikes/spike_statsbomb.py
"""

from collections import defaultdict

from _common import save_result, table

from ffstats.config import load_leagues
from ffstats.net import download_json, make_client
from ffstats.paths import bronze_dir

TREE_URL = "https://api.github.com/repos/statsbomb/open-data/git/trees/master?recursive=1"
RAW_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master"
SAMPLES = 2


def main() -> None:
    dest = bronze_dir("statsbomb")
    with make_client() as client:
        tree = client.get(TREE_URL).raise_for_status().json()
        comps = download_json(
            client, f"{RAW_URL}/data/competitions.json", dest / "competitions.json"
        )
        files = defaultdict(lambda: {"ficheros": 0, "bytes": 0})
        event_files = []
        for item in tree["tree"]:
            parts = item["path"].split("/")
            if item["type"] != "blob" or len(parts) < 3 or parts[0] != "data":
                continue
            files[parts[1]]["ficheros"] += 1
            files[parts[1]]["bytes"] += item.get("size", 0)
            if parts[1] == "events":
                event_files.append(item["path"])

        sample_counts = []
        for path in event_files[:SAMPLES]:
            events = download_json(client, f"{RAW_URL}/{path}", dest / path.split("/")[-1])
            sample_counts.append(len(events))

    avg_events = sum(sample_counts) / len(sample_counts)
    n_matches = files["events"]["ficheros"]
    rows = [
        {"carpeta": k, "ficheros": v["ficheros"], "GB": round(v["bytes"] / 1e9, 2)}
        for k, v in sorted(files.items())
    ]
    print(f"Árbol truncado por GitHub: {tree.get('truncated')}\n")
    table(rows, ["carpeta", "ficheros", "GB"])
    print(
        f"\nPartidos con eventos: {n_matches:,} · ~{avg_events:,.0f} eventos/partido (muestra)"
        f" → ~{n_matches * avg_events / 1e6:.1f} millones de eventos"
    )

    ours = {lg.statsbomb: lg.key for lg in load_leagues() if lg.statsbomb}
    print("\n## Temporadas disponibles de nuestras ligas\n")
    league_rows = []
    for c in comps:
        if c["competition_id"] in ours:
            league_rows.append(
                {
                    "liga": ours[c["competition_id"]],
                    "nombre_statsbomb": c["competition_name"],
                    "temporada": c["season_name"],
                }
            )
    table(league_rows, ["liga", "nombre_statsbomb", "temporada"])

    save_result(
        "statsbomb",
        {
            "truncated": tree.get("truncated"),
            "folders": rows,
            "matches_with_events": n_matches,
            "avg_events_per_match_sample": avg_events,
            "estimated_events": round(n_matches * avg_events),
            "competitions_total": len({c["competition_id"] for c in comps}),
            "our_league_seasons": league_rows,
        },
    )


if __name__ == "__main__":
    main()
