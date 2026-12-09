"""Línea de comandos del pipeline.

Ejemplos:
    uv run ffstats ingest xgtables          # archivo + temporada en curso
    uv run ffstats ingest transfermarkt
    uv run ffstats silver all
    uv run ffstats crosswalk                # cruce de ids Understat ↔ Transfermarkt
    uv run ffstats gold                     # modelo en estrella con dbt + tests
    uv run ffstats gold --select dim_player+  # solo un modelo y lo que depende de él
    uv run ffstats run                      # ingest + silver + crosswalk + gold
"""

from __future__ import annotations

import argparse

from ffstats import crosswalk, gold
from ffstats.config import load_leagues
from ffstats.net import make_client
from ffstats.silver import config as config_silver
from ffstats.silver import transfermarkt as tm_silver
from ffstats.silver import xgtables as xgt_silver
from ffstats.sources import transfermarkt as tm_source
from ffstats.sources import xgtables as xgt_source

SOURCES = ("xgtables", "transfermarkt")


def ingest(source: str) -> None:
    slugs = [lg.xgtables for lg in load_leagues() if lg.xgtables]
    with make_client() as client:
        if source in ("xgtables", "all"):
            print("== Ingesta xGTables")
            xgt_source.ingest_archive(client, slugs)
            xgt_source.ingest_current(client, slugs)
        if source in ("transfermarkt", "all"):
            print("== Ingesta Transfermarkt")
            tm_source.ingest(client)


def silver(source: str) -> None:
    print("== Silver config (registro de ligas)")
    config_silver.build()
    if source in ("xgtables", "all"):
        print("== Silver xGTables")
        xgt_silver.build_archive()
        xgt_silver.build_current()
    if source in ("transfermarkt", "all"):
        print("== Silver Transfermarkt")
        tm_silver.build()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ffstats", description="Pipeline de datos de FFStats")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_ in (("ingest", "descarga a bronze"), ("silver", "bronze → Parquet")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("source", choices=(*SOURCES, "all"))
    sub.add_parser("crosswalk", help="cruce de ids entre fuentes")
    p = sub.add_parser("gold", help="silver → modelo en estrella (dbt) y tests de calidad")
    p.add_argument("--select", help="selector de dbt, p. ej. 'fct_shot' o 'dim_player+'")
    sub.add_parser("run", help="ingest + silver + crosswalk + gold")
    args = parser.parse_args(argv)

    if args.command == "ingest":
        ingest(args.source)
    elif args.command == "silver":
        silver(args.source)
    elif args.command == "crosswalk":
        print("== Cruce de identidades")
        crosswalk.build()
    elif args.command == "gold":
        print("== Gold (dbt)")
        gold.build(args.select)
    else:
        ingest("all")
        silver("all")
        print("== Cruce de identidades")
        crosswalk.build()
        print("== Gold (dbt)")
        gold.build()


if __name__ == "__main__":
    main()
