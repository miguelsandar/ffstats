# FFStats

Análisis y clasificación de futbolistas con datos: pipeline en Python y SQL y web interactiva.
Proyecto personal y no comercial.

- Qué es y cómo se va a construir: [PROYECTO.md](PROYECTO.md)
- Resultado de la prueba de fuentes de datos (fase 0): [docs/fase0-fuentes.md](docs/fase0-fuentes.md)
- Definiciones matemáticas y validación: [docs/metodologia.md](docs/metodologia.md)
- Cruce de identidades entre fuentes: [docs/cruce-identidades.md](docs/cruce-identidades.md)
- Arquitectura bronze/silver/gold y modelo en estrella: [docs/arquitectura-datos.md](docs/arquitectura-datos.md)

## Puesta en marcha

Requisitos: [uv](https://docs.astral.sh/uv/) (`brew install uv`). uv instala Python 3.12 si hace falta.

```bash
uv sync                 # crea .venv e instala dependencias
uv run pytest           # tests
uv run ruff check .     # estilo y errores
```

## Pipeline

```bash
uv run ffstats run                    # todo: bronze → silver → cruce → gold
uv run ffstats ingest xgtables        # solo descarga (xgtables | transfermarkt | all)
uv run ffstats silver all             # solo bronze → silver
uv run ffstats crosswalk              # cruce de ids Understat ↔ Transfermarkt
uv run ffstats gold                   # silver → modelo en estrella (dbt) + 109 tests de calidad
```

- `data/bronze/`: ficheros tal cual llegan, guardados por fecha de extracción. El archivo de Understat se baja una sola vez porque ya no cambia.
- `data/silver/`: tablas Parquet limpias, una por tipo y fuente, más el cruce de ids.
- `data/gold/ffstats.duckdb`: esquema en estrella (`dim_*`, `fct_*`) y tablas para la web (`mart_*`), en el esquema `gold`.

## Estructura

```
config/leagues.toml   registro de ligas con su id en cada fuente
src/ffstats/          código del pipeline (paquete Python): ingesta, silver y cruce
transform/            proyecto dbt (capa gold): modelos SQL, seeds y tests de calidad
scripts/spikes/       pruebas de fuentes de la fase 0
tests/                tests
docs/                 documentación y decisiones
data/                 lago de datos local: bronze / silver / gold (no se sube a git)
```

## Pruebas de fuentes (fase 0)

```bash
uv run python scripts/spikes/spike_xgtables.py
uv run python scripts/spikes/spike_transfermarkt.py
uv run python scripts/spikes/spike_statsbomb.py
uv run python scripts/spikes/spike_espn.py
uv run python scripts/spikes/spike_understat.py
uv run python scripts/spikes/spike_api_football.py   # necesita API_FOOTBALL_KEY en .env
```

## Fuentes y atribución

Datos de Transfermarkt (vía transfermarkt-datasets, CC0), Understat (vía xGTables.io), Sportmonks
(vía xGTables.io), StatsBomb Open Data, ESPN y API-Football. Cada fuente conserva sus condiciones
de uso. Este proyecto no redistribuye los datos crudos.
