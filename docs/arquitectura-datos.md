# Arquitectura de datos: bronze, silver y gold

Código: [`src/ffstats/`](../src/ffstats/) (bronze y silver, en Python) y [`transform/`](../transform/) (gold, con dbt). Ejecución completa: `uv run ffstats run`.

## La idea: capas de calidad creciente

La **arquitectura medallón** (*medallion architecture*) organiza los datos en tres capas. Cada una se construye solo a partir de la anterior y tiene una responsabilidad distinta:

```mermaid
flowchart LR
  F["Fuentes<br/>xGTables · Transfermarkt · ESPN…"] -->|ingest| B[("Bronze<br/>tal cual llega")]
  B -->|silver| S[("Silver<br/>limpio y tipado")]
  S -->|"gold (dbt)"| G[("Gold<br/>modelo en estrella")]
  G --> W["Web · ML · análisis"]
```

| Capa | Qué contiene | Regla de oro | En FFStats |
|---|---|---|---|
| **Bronze** | Los ficheros exactamente como los da la fuente (CSV, JSON, csv.gz) | **Inmutable**: nunca se modifica, solo se añade una carpeta nueva por fecha de extracción | `data/bronze/<fuente>/<AAAA-MM-DD>/` |
| **Silver** | Tablas limpias en Parquet: tipos correctos, temporadas unidas, columnas homogéneas y **el cruce de ids entre fuentes** | **Una tabla por entidad y fuente**. Todavía no responde preguntas de negocio, pero ya es fiable | `data/silver/<fuente>/*.parquet` |
| **Gold** | Modelo dimensional (dimensiones y hechos) y tablas anchas para consumir | **Pensada para quien la usa** (web, ML, análisis), con tests que garantizan su calidad | `data/gold/ffstats.duckdb` |

### Por qué separarlo así

- **Reproducibilidad.** Si mañana se descubre un error en la limpieza o en el cruce, se rehace silver y gold desde bronze sin volver a descargar nada. Esto ya importa aquí: Understat está caído y el dataset de Transfermarkt está congelado, así que la copia en bronze es la única que tenemos.
- **Depuración.** Si un número de la web está mal, se puede seguir hacia atrás capa a capa hasta el fichero original y la fecha en que se descargó.
- **Separación de responsabilidades.** Descargar (red, límites de peticiones, reintentos), limpiar (tipos, esquemas que cambian entre temporadas) y modelar (preguntas de negocio) son problemas distintos con herramientas distintas.
- **Coste.** Cada capa se recalcula solo cuando cambia la anterior. Gold tarda unos 3 segundos; bronze, minutos.

### ETL frente a ELT

En la asignatura se vio **ETL** (*extract → transform → load*): Pentaho transforma los datos *antes* de cargarlos en el almacén. Los proyectos actuales suelen hacer **ELT**: primero se carga el dato crudo (bronze) y se transforma *dentro* del motor analítico con SQL (dbt sobre DuckDB). Como el almacenamiento es barato y los motores columnares son muy rápidos, conviene guardar el crudo y transformar después, todas las veces que haga falta.

### Equivalencias con Almacenes y Minería de Datos

| Concepto de la asignatura | Aquí |
|---|---|
| Área de *staging* / *landing* | Bronze |
| ODS, limpieza e integración, gestión de claves | Silver, incluido el cruce de identidades |
| Data warehouse (esquema en estrella, Kimball) | Gold: `dim_*` y `fct_*` |
| Data marts | Gold: `mart_*` |
| Transformaciones de Pentaho (Spoon) | Modelos SQL de dbt, versionados en git |
| Cubo OLAP de Mondrian/Saiku | Consultas `GROUP BY` sobre DuckDB (y los gráficos de la web) |
| SCD tipo 2 | `dim_player_history` |

## Gold en detalle

### Por qué dbt

dbt convierte cada `SELECT` de un fichero `.sql` en una vista o tabla y resuelve solo el orden de ejecución a partir de `ref()`. Además:

- todo el modelo es SQL versionado en git, revisable como cualquier código;
- los **tests de calidad de datos** se declaran junto a los modelos y se ejecutan en cada build;
- genera documentación y el grafo de dependencias (`dbt docs generate`).

Es la herramienta estándar del *analytics engineering*. Con `dbt-duckdb`, el almacén es un único fichero sin servidor que lee los Parquet de silver directamente.

### Subcapas dentro de dbt

| Carpeta | Materialización | Qué hace |
|---|---|---|
| `models/staging/` (esquema `staging`) | Vistas | Una por tabla de silver: renombra, tipa y deriva columnas triviales (metros, ángulo de tiro, `is_penalty`). No une tablas ni cambia el grano |
| `models/intermediate/` (esquema `intermediate`) | Vistas | Piezas reutilizables: `int_player_identity` (id de Understat → `player_key`) e `int_fixture_sides` (partido × lado → club) |
| `models/marts/` (esquema `gold`) | Tablas | El esquema en estrella y las tablas anchas |
| `seeds/` | Tablas desde CSV | Reglas fijas versionadas: posición de Understat o de Transfermarkt → grupo posicional |

### El esquema en estrella

```mermaid
erDiagram
  dim_player ||--o{ fct_player_match : player_key
  dim_player ||--o{ fct_shot : player_key
  dim_player ||--o{ fct_player_season : player_key
  dim_player ||--o{ dim_player_history : "SCD2"
  dim_club ||--o{ fct_player_match : club_id
  dim_club ||--o{ fct_team_match : club_id
  dim_league ||--o{ fct_player_match : league_key
  dim_season ||--o{ fct_player_match : season
  fct_player_match }o--|| fct_team_match : "fixture_id + club_id"
```

| Tabla | Grano (qué es una fila) | Filas |
|---|---|---|
| `dim_player` | Un jugador | 7.821 |
| `dim_player_history` | Una versión del jugador (SCD2) | 169.497 |
| `dim_club` | Un club de Transfermarkt | 796 |
| `dim_league` | Una liga del registro | 10 |
| `dim_season` | Una temporada (2017/18 a 2026/27) | 10 |
| `fct_player_match` | Jugador × partido | 478.431 |
| `fct_shot` | Un tiro (sin autogoles) | 404.038 |
| `fct_team_match` | Equipo × partido | 32.222 |
| `fct_player_season` | Jugador × temporada × liga × club | 25.257 |
| `mart_player_season_stats` | Igual que el anterior, con métricas por 90 y valor de mercado | 25.257 |

**Clave de jugador.** `player_key` vale `tm-<id de Transfermarkt>` cuando el cruce está aceptado y `us-<id de Understat>` cuando no. Así, los duplicados de Understat (una persona con dos ids) quedan unidos en un solo jugador, y los casos dudosos no se mezclan con nadie.

**Posición de cada temporada.** Para cada jugador, temporada y club se elige el grupo posicional (POR, DFC, LAT, MC, EXT, DC) con más minutos como titular y, dentro de él, el puesto concreto con más minutos. `position_share` guarda qué parte de esos minutos jugó en ese grupo. Si nunca fue titular, se usa la posición de Transfermarkt. Dos asignaciones del seed se decidieron con datos:

- `DML`/`DMR` son carrileros (Dimarco, Lazzari, Dumfries…), así que van a LAT.
- `FWL`/`FWR` siempre aparecen con exactamente un `FW` (6.133 de 6.133 alineaciones), es decir, son los extremos de un tridente (Salah, Saka, Vinícius…), así que van a EXT. Con este cambio, la proporción media de minutos en su grupo sube de 0,773 a 0,825 en EXT y de 0,892 a 0,907 en DC. El test `assert_fwl_fwr_imply_front_three` vigila que la premisa se siga cumpliendo.

### SCD tipo 2: `dim_player_history`

Transfermarkt revisa el valor de mercado de cada jugador varias veces por temporada, y en cada revisión anota también su club. Cada revisión abre una **versión** del jugador. Ejemplo real (Lamine Yamal, últimas versiones):

| player_key | club_name | market_value_eur | valid_from | valid_to | is_current |
|---|---|---|---|---|---|
| tm-937958 | FC Barcelona | 150.000.000 | 2024-10-11 | 2024-12-27 | false |
| tm-937958 | FC Barcelona | 180.000.000 | 2024-12-27 | 2025-06-09 | false |
| tm-937958 | FC Barcelona | 200.000.000 | 2025-06-09 | 2025-12-12 | false |
| tm-937958 | FC Barcelona | 200.000.000 | 2025-12-12 | 2026-06-05 | false |
| tm-937958 | FC Barcelona | 200.000.000 | 2026-06-05 | 9999-12-31 | true |

Su valor al cierre de la 2024/25 (30 de junio de 2025) cae en la tercera versión: 200 millones.

Los intervalos son semiabiertos `[valid_from, valid_to)` y se construyen con `LEAD(valued_on)` sobre las revisiones ordenadas por fecha. Así se puede responder *"¿qué valía y dónde jugaba en tal fecha?"* con una consulta *point-in-time*:

```sql
join dim_player_history h
  on h.player_key = f.player_key
 and fecha >= h.valid_from and fecha < h.valid_to
```

`mart_player_season_stats` la usa para el valor de mercado al cierre de cada temporada (30 de junio). Lo consigue el 99,9 % de las temporadas con al menos 450 minutos.

### Tests de calidad (109 en cada build)

- **Genéricos**, declarados en YAML: `unique` y `not_null` en todas las claves, `relationships` entre hechos y dimensiones (integridad referencial) y `accepted_values` en grupos posicionales, estados del cruce y situaciones de tiro.
- **Singulares** (`transform/tests/`), que comprueban reglas del dominio:

| Test | Regla |
|---|---|
| `assert_team_minutes_in_range` | Cada equipo suma entre 800 y 1.000 minutos por partido (no se pierden ni se duplican jugadores) |
| `assert_player_goals_match_score` | Goles de los jugadores + autogoles del rival = marcador. La única excepción permitida son los resultados administrativos con nota (hay uno: fallo de la DFB de enero de 2025) |
| `assert_scd2_valid_intervals` | Ningún intervalo vacío, sin huecos ni solapes y exactamente una versión vigente por jugador |
| `assert_crosswalk_minutes_coverage` | Al menos el 99,9 % de los minutos tienen jugador cruzado con Transfermarkt |
| `assert_non_penalty_metrics_consistent` | Quitar los penaltis nunca da más xG, goles o tiros que el total |
| `assert_fwl_fwr_imply_front_three` | FWL/FWR solo aparecen junto a un único FW |

### Validación independiente de gold

El npxG (xG sin penaltis) de gold se **deriva** restando el xG de los penaltis tirados (de `fct_shot`) al xG de cada partido. Understat publica por separado su propio npxG por temporada, que no se usa en el cálculo, así que compararlos es una prueba objetiva. Sobre 24.612 temporadas de jugador:

| Prueba | Resultado |
|---|---|
| Correlación entre el npxG derivado y el publicado | 1,000 |
| Temporadas con diferencia de npxG menor de 0,05 | 99,94 % |
| Goles sin penalti idénticos | 100 % |

### Cómo ejecutarlo

```bash
uv run ffstats gold                        # build completo: seeds, modelos y tests
uv run ffstats gold --select dim_player+   # un modelo y todo lo que depende de él
cd transform && uv run dbt docs generate --profiles-dir . && uv run dbt docs serve --profiles-dir .
```

Para explorar los datos: abre `data/gold/ffstats.duckdb` con DuckDB (CLI, Python o DBeaver) o con la extensión de bases de datos de JetBrains, y consulta el esquema `gold`.
