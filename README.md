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
uv run ffstats run                    # todo: bronze → silver → cruce → gold → web
uv run ffstats ingest espn            # solo descarga (xgtables | transfermarkt | espn | all)
uv run ffstats silver all             # solo bronze → silver
uv run ffstats crosswalk              # cruce de ids: Understat ↔ Transfermarkt y temporada en curso
uv run ffstats gold                   # silver → modelo en estrella (dbt) + tests de calidad
uv run ffstats validate               # prueba la corrección por minutos con temporadas reservadas
uv run ffstats export                 # gold → JSON para la web
```

- `data/bronze/`: ficheros tal cual llegan, guardados por fecha de extracción. El archivo de Understat se baja una sola vez porque ya no cambia. De ESPN se guardan las plantillas de cada semana y el resumen de cada partido terminado (una sola vez: la primera ingesta hace unas 650 peticiones y cada semana unas 45).
- Temporadas: 2017/18-2025/26 con Understat (xG por disparo); 2026/27 con ESPN (minutos, goles, tiros, sin xG). La foto de Sportmonks del 2 de diciembre de 2026 se guarda aparte como validación.
- `data/silver/`: tablas Parquet limpias, una por tipo y fuente, más el cruce de ids.
- `data/gold/ffstats.duckdb`: esquema en estrella (`dim_*`, `fct_*`) y tablas para la web (`mart_*`), en el esquema `gold`.
- `data/web/`: los JSON que lee la web (jugadores por temporada y una ficha por jugador).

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
