"""Fase 0 · API-Football (plan gratuito): ¿sirve para la temporada actual?

Necesita API_FOOTBALL_KEY en el fichero .env (ver .env.example).
Gasta unas 4 de las 100 peticiones diarias del plan gratuito:
  1. /status                       → plan y peticiones usadas
  2. /leagues?season=2026          → nombres reales de nuestros ids y cobertura
  3. /players?league=140&season=2026 → ¿deja consultar la temporada actual?
  4. /players?league=140&season=2025 → comparación con la temporada pasada

Uso: uv run python scripts/spikes/spike_api_football.py
"""

import json
import os
import sys

from _common import save_result, table
from dotenv import load_dotenv

from ffstats.config import load_leagues
from ffstats.net import make_client, polite_get
from ffstats.paths import REPO_ROOT, bronze_dir

BASE_URL = "https://v3.football.api-sports.io"
CURRENT, PREVIOUS = 2026, 2025
TEST_LEAGUE = 140  # LaLiga


def main() -> None:
    load_dotenv(REPO_ROOT / ".env")
    key = os.getenv("API_FOOTBALL_KEY")
    if not key:
        sys.exit("Falta API_FOOTBALL_KEY en .env. Copia .env.example a .env y pon tu clave.")

    dest = bronze_dir("api_football")
    result: dict = {}
    with make_client(headers={"x-apisports-key": key}) as client:

        def call(path: str, **params) -> dict:
            data = polite_get(client, f"{BASE_URL}/{path}", params=params, delay=7).json()
            if isinstance(data.get("response"), dict):
                data["response"].pop("account", None)  # datos personales fuera de bronze
            name = path + "_" + "_".join(f"{k}{v}" for k, v in params.items())
            (dest / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False))
            return data

        status = call("status")["response"]
        status.pop("account", None)  # nombre y email: no se guardan
        result["status"] = status
        plan = status.get("subscription", {}).get("plan")
        print(f"Plan: {plan} · peticiones: {status.get('requests')}")

        ours = {lg.api_football: lg for lg in load_leagues() if lg.api_football}
        leagues = call("leagues", season=CURRENT)
        rows = []
        for item in leagues.get("response", []):
            lid = item["league"]["id"]
            if lid in ours:
                cov = item["seasons"][0]["coverage"]
                rows.append(
                    {
                        "liga": ours[lid].key,
                        "id": lid,
                        "nombre_api": item["league"]["name"],
                        "pais": item["country"]["name"],
                        "players": cov.get("players"),
                        "stats_jugador_partido": cov["fixtures"].get("statistics_players"),
                    }
                )
        missing = sorted(set(ours) - {r["id"] for r in rows})
        print(f"\n## Ligas en temporada {CURRENT}\n")
        table(rows, ["liga", "id", "nombre_api", "pais", "players", "stats_jugador_partido"])
        if missing:
            print(f"\n⚠️  Ids no encontrados para {CURRENT}: {missing}")
        result["leagues"] = rows
        result["errors_leagues"] = leagues.get("errors")

        for season in (CURRENT, PREVIOUS):
            data = call("players", league=TEST_LEAGUE, season=season)
            errors, paging = data.get("errors"), data.get("paging")
            print(f"\n## /players LaLiga {season}: errores={errors or 'ninguno'} · paging={paging}")
            entry = {"errors": errors, "paging": paging, "results": data.get("results")}
            if data.get("response"):
                stats = data["response"][0]["statistics"][0]
                entry["stat_groups"] = {
                    k: list(v) if isinstance(v, dict) else v for k, v in stats.items()
                }
                print("Grupos de estadísticas:", ", ".join(stats))
            result[f"players_{season}"] = entry

    save_result("api_football", result)


if __name__ == "__main__":
    main()
