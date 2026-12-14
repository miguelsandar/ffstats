"""Línea de comandos del pipeline.

Ejemplos:
    uv run ffstats ingest xgtables          # archivo de Understat (2017/18 a 2025/26)
    uv run ffstats ingest transfermarkt
    uv run ffstats ingest espn              # plantillas de la temporada en curso
    uv run ffstats silver all
    uv run ffstats crosswalk                # cruce de ids entre fuentes (2017-2026 y en curso)
    uv run ffstats gold                     # modelo en estrella con dbt + tests
    uv run ffstats gold --select dim_player+  # solo un modelo y lo que depende de él
    uv run ffstats validate                 # prueba la contracción con temporadas reservadas
    uv run ffstats export                   # gold → JSON para la web en data/web/
    uv run ffstats run                      # ingest + silver + crosswalk + gold + export
"""

from __future__ import annotations

import argparse

from ffstats import crosswalk, crosswalk_current, export, gold, validate
from ffstats.config import active_leagues
from ffstats.net import make_client
from ffstats.silver import config as config_silver
from ffstats.silver import espn as espn_silver
from ffstats.silver import transfermarkt as tm_silver
from ffstats.silver import xgtables as xgt_silver
from ffstats.sources import espn as espn_source
from ffstats.sources import transfermarkt as tm_source
from ffstats.sources import xgtables as xgt_source

SOURCES = ("xgtables", "transfermarkt", "espn")


def ingest(source: str) -> None:
    leagues = active_leagues()
    slugs = [lg.xgtables for lg in leagues if lg.xgtables]
    with make_client() as client:
        if source in ("xgtables", "all"):
            print("== Ingesta xGTables")
            # Solo el archivo de Understat. Desde el 8 de diciembre de 2026, xGTables pide
            # que la temporada en curso (datos de Sportmonks) no se recoja de forma automática.
            xgt_source.ingest_archive(client, slugs)
        if source in ("transfermarkt", "all"):
            print("== Ingesta Transfermarkt")
            tm_source.ingest(client)
        if source in ("espn", "all"):
            print("== Ingesta ESPN")
            espn_source.ingest(client, leagues)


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
    if source in ("espn", "all"):
        print("== Silver ESPN")
        espn_silver.build()


def cross() -> None:
    print("== Cruce de identidades 2017-2026 (Understat ↔ Transfermarkt)")
    crosswalk.build()
    print("== Cruce de identidades de la temporada en curso (ESPN ↔ Transfermarkt)")
    crosswalk_current.build()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ffstats", description="Pipeline de datos de FFStats")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_ in (("ingest", "descarga a bronze"), ("silver", "bronze → Parquet")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("source", choices=(*SOURCES, "all"))
    sub.add_parser("crosswalk", help="cruce de ids entre fuentes")
    p = sub.add_parser("gold", help="silver → modelo en estrella (dbt) y tests de calidad")
    p.add_argument("--select", help="selector de dbt, p. ej. 'fct_shot' o 'dim_player+'")
    sub.add_parser("validate", help="validación de la contracción con temporadas reservadas")
    sub.add_parser("export", help="gold → ficheros JSON para la web")
    sub.add_parser("run", help="ingest + silver + crosswalk + gold + export")
    args = parser.parse_args(argv)

    if args.command == "ingest":
        ingest(args.source)
    elif args.command == "silver":
        silver(args.source)
    elif args.command == "crosswalk":
        cross()
    elif args.command == "gold":
        print("== Gold (dbt)")
        gold.build(args.select)
    elif args.command == "validate":
        print("== Validación de la contracción bayesiana")
        validate.run()
    elif args.command == "export":
        print("== Exportación para la web")
        export.build()
    else:
        ingest("all")
        silver("all")
        cross()
        print("== Gold (dbt)")
        gold.build()
        print("== Exportación para la web")
        export.build()


if __name__ == "__main__":
    main()
