"""Fase 0 · API pública (no documentada) de ESPN: plan B de datos básicos.

Para cada liga: temporada en curso y qué estadísticas por jugador trae el
resumen de un partido ya jugado de la última semana.

Uso: uv run python scripts/spikes/spike_espn.py
"""

from datetime import date, timedelta

from _common import save_result, table

from ffstats.config import load_leagues
from ffstats.net import make_client, polite_get

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"


def last_completed(client, code: str, max_days: int = 7) -> tuple[str | None, list[dict]]:
    """Busca hacia atrás, día a día, el último día con partidos terminados.

    El scoreboard de ESPN no acepta rangos de fechas, solo un día por petición.
    """
    season = None
    for back in range(max_days + 1):
        day = date.today() - timedelta(days=back)
        resp = polite_get(
            client, f"{BASE_URL}/{code}/scoreboard", params={"dates": f"{day:%Y%m%d}"}
        )
        if resp.status_code != 200:
            continue
        data = resp.json()
        season = season or (data.get("leagues") or [{}])[0].get("season", {}).get("displayName")
        done = [e for e in data.get("events", []) if e["status"]["type"]["completed"]]
        if done:
            return season, done
    return season, []


def main() -> None:
    rows, stat_names = [], set()
    with make_client() as client:
        for lg in load_leagues():
            if not lg.espn:
                continue
            season, done = last_completed(client, lg.espn)
            row = {
                "liga": lg.key,
                "codigo_espn": lg.espn,
                "temporada": season,
                "partidos_ultimo_dia": len(done),
            }
            if done:
                url = f"{BASE_URL}/{lg.espn}/summary"
                summary = polite_get(client, url, params={"event": done[0]["id"]})
                rosters = summary.json().get("rosters", [])
                players = [p for r in rosters for p in r.get("roster", [])]
                names = {s["name"] for p in players for s in p.get("stats", [])}
                stat_names |= names
                row["jugadores_con_stats"] = sum(1 for p in players if p.get("stats"))
            rows.append(row)

    table(rows, ["liga", "codigo_espn", "temporada", "partidos_ultimo_dia", "jugadores_con_stats"])
    print(f"\nEstadísticas por jugador y partido: {sorted(stat_names)}")
    save_result("espn", {"leagues": rows, "player_stats": sorted(stat_names)})


if __name__ == "__main__":
    main()
