"""Fase 0 · xGTables.io (archivo de Understat + temporada actual vía Sportmonks).

Lee los dos directorios JSON públicos y resume qué hay para cada liga:
temporada 2026/27 (jugadores, partidos con xG) y archivo histórico de
Understat (temporadas, tiros con coordenadas). Solo descarga los índices.

Uso: uv run python scripts/spikes/spike_xgtables.py
"""

from _common import save_result, table

from ffstats.net import download_json, make_client
from ffstats.paths import bronze_dir

BASE_URL = "https://www.xgtables.io"


def main() -> None:
    dest = bronze_dir("xgtables")
    with make_client() as client:
        current = download_json(client, f"{BASE_URL}/data/index.json", dest / "index.json")
        history = download_json(
            client, f"{BASE_URL}/history/index.json", dest / "history_index.json"
        )

    current_rows = []
    for comp in current["competitions"]:
        for season in comp["seasons"]:
            stage_xg = sum(st.get("with_xg", 0) for st in season.get("stages", []))
            current_rows.append(
                {
                    "competicion": comp["slug"],
                    "temporada": season["label"],
                    "fuente": season.get("source"),
                    "jugadores": season.get("players"),
                    "partidos_jugados": season.get("results"),
                    "partidos_con_xg": stage_xg,
                }
            )

    archive: dict[str, dict] = {}
    for s in history["seasons"]:
        a = archive.setdefault(s["league"], {"temporadas": [], "tiros": 0, "jugadores": 0})
        a["temporadas"].append(s["season"])
        a["tiros"] += s.get("shots", 0)
        a["jugadores"] += s.get("players", 0)

    def label(year: int) -> str:
        return f"{year}/{(year + 1) % 100:02d}"

    archive_rows = [
        {
            "liga": lg,
            "temporadas": f"{label(min(a['temporadas']))} a {label(max(a['temporadas']))}",
            "n_temporadas": len(a["temporadas"]),
            "tiros": a["tiros"],
            "filas_jugador_temporada": a["jugadores"],
        }
        for lg, a in archive.items()
    ]

    print(f"Datos actualizados: {current.get('data_updated_at')}\n")
    print("## Temporada actual\n")
    table(
        current_rows,
        ["competicion", "temporada", "fuente", "jugadores", "partidos_jugados", "partidos_con_xg"],
    )
    print(f"\n## Archivo histórico ({history.get('provider')})\n")
    table(archive_rows, ["liga", "temporadas", "n_temporadas", "tiros", "filas_jugador_temporada"])
    total_shots = sum(r["tiros"] for r in archive_rows)
    print(f"\nTotal de tiros con coordenadas y xG en el archivo: {total_shots:,}")

    save_result(
        "xgtables",
        {
            "data_updated_at": current.get("data_updated_at"),
            "current": current_rows,
            "archive": archive_rows,
            "total_shots": total_shots,
        },
    )


if __name__ == "__main__":
    main()
