"""Fase 0 · Understat: ¿está disponible?

Understat no tiene API oficial. Este script solo comprueba si la web
responde con contenido real o con la página de mantenimiento.

Uso: uv run python scripts/spikes/spike_understat.py
"""

from _common import save_result

from ffstats.net import make_client

URL = "https://understat.com/league/La_liga"
MAINTENANCE_MARK = "We will come back soon"


def main() -> None:
    with make_client() as client:
        resp = client.get(URL)
    up = resp.status_code == 200 and MAINTENANCE_MARK not in resp.text
    print(f"HTTP {resp.status_code} · {'DISPONIBLE' if up else 'EN MANTENIMIENTO / CAÍDO'}")
    save_result("understat", {"url": URL, "status": resp.status_code, "available": up})


if __name__ == "__main__":
    main()
