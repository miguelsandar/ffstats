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
| `models/intermediate/` (esquema `intermediate`) | Vistas | Piezas reutilizables: `int_player_identity` (id de Understat → `player_key`), `int_espn_player_identity` (id de ESPN → `player_key`), `int_fixture_sides` (partido × lado → club) e `int_player_match_all` (partidos de Understat y de ESPN juntos) |
| `models/marts/` (esquema `gold`) | Tablas | El esquema en estrella y las tablas anchas |
| `seeds/` | Tablas desde CSV | Reglas fijas versionadas: posición de Understat, Transfermarkt o ESPN → grupo posicional |

### El esquema en estrella

```mermaid
erDiagram
  dim_player ||--o{ fct_player_match : player_key
  dim_player ||--o{ fct_player_match_espn : player_key
  dim_player ||--o{ fct_player_season_sportmonks : player_key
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
| `dim_player` | Un jugador | 8.278 |
| `dim_player_history` | Una versión del jugador (SCD2) | 169.497 |
| `dim_club` | Un club de Transfermarkt | 800 |
| `dim_league` | Una liga del registro | 10 |
| `dim_season` | Una temporada (2017/18 a 2026/27) | 10 |
| `fct_player_match` | Jugador × partido de Understat (2017/18 a 2025/26) | 478.431 |
| `fct_player_match_espn` | Jugador × partido de ESPN (2026/27), sin xG | 20.569 |
| `fct_shot` | Un tiro (sin autogoles) | 404.038 |
| `fct_team_match` | Equipo × partido | 32.222 |
| `fct_player_season` | Jugador × temporada × liga × club, de los dos hechos de partido | 27.626 |
| `fct_player_season_sportmonks` | Jugador × club × fecha de la foto de Sportmonks | 2.346 |
| `agg_player_season` | Jugador × temporada, con todos sus clubes sumados | 26.401 |
| `metric_credibility` | Métrica × posición × fuente: cuánto hay que fiarse de cada métrica (κ) | 99 |
| `fct_player_season_metric` | Jugador × temporada × métrica: tasa bruta, contraída, fiabilidad y percentiles | 283.758 |
| `mart_player_season` | Igual que `agg_player_season`, con nombre, edad, clubes y valor: la tabla de la web | 26.401 |
| `mart_player_season_stats` | Igual que `fct_player_season`, con métricas por 90 y valor de mercado, para análisis por club | 27.626 |

**Clave de jugador.** `player_key` vale `tm-<id de Transfermarkt>` cuando el cruce está aceptado y `us-<id de Understat>` o `es-<id de ESPN>` cuando no. Gracias a la clave común, un jugador de 2025/26 (Understat) y el mismo en 2026/27 (ESPN) son una sola fila de `dim_player`. Así, los duplicados de Understat (una persona con dos ids) quedan unidos en un solo jugador, y los casos dudosos no se mezclan con nadie.

**Posición de cada temporada.** Para cada jugador, temporada y club se elige el grupo posicional (POR, DFC, LAT, MC, EXT, DC) con más minutos como titular y, dentro de él, el puesto concreto con más minutos. `position_share` guarda qué parte de esos minutos jugó en ese grupo. Si nunca fue titular, se usa la posición de Transfermarkt. Dos asignaciones del seed se decidieron con datos:

- `DML`/`DMR` son carrileros (Dimarco, Lazzari, Dumfries…), así que van a LAT.
- `FWL`/`FWR` siempre aparecen con exactamente un `FW` (6.133 de 6.133 alineaciones), es decir, son los extremos de un tridente (Salah, Saka, Vinícius…), así que van a EXT. Con este cambio, la proporción media de minutos en su grupo sube de 0,773 a 0,825 en EXT y de 0,892 a 0,907 en DC. El test `assert_fwl_fwr_imply_front_three` vigila que la premisa se siga cumpliendo.

### Temporada en curso: un hecho conformado

Understat cubre hasta 2025/26 y ESPN la 2026/27. Cada fuente tiene su propio hecho de partido, con su grano y sus columnas (ESPN no tiene xG; Understat no tiene faltas ni tiros a puerta). `fct_player_season` los une con `union all by name` en un solo hecho **conformado** (mismas dimensiones y mismas medidas donde existen) y anota de dónde sale cada fila en `stats_source` (`understat` o `espn`). Así la web consulta una sola tabla y sabe qué métricas tiene cada temporada.

La foto de Sportmonks (2 de diciembre de 2026) es un hecho de **instantánea periódica** aparte, `fct_player_season_sportmonks`: su xG es de otro modelo y no se mezcla con el de Understat. Solo existe en local, porque xGTables ya no permite descargarla: si falta, `ffstats gold` omite sus modelos y sus tests (etiqueta `sportmonks` en dbt) y el resto se construye igual. Nada de lo que se publica sale de ella.

**Posiciones de ESPN.** ESPN no da el puesto, sino la casilla dentro de la formación, y su significado depende de la formación, que ESPN también da (`4-2-3-1`). En un 4-2-3-1, `LM`/`RM` son el doble pivote; en un 4-4-2, los interiores de banda; con tres centrales, los carrileros. `fct_player_match_espn` lee las líneas de la formación:

| Casilla | Regla |
|---|---|
| `LM`/`RM` | LAT con tres centrales; si no, MC si su línea (la primera de medios con 2 o más) es de 2-3 jugadores y EXT si es de 4-5 |
| `SW` | MC si la segunda línea es de un jugador (3-1-4-2, 4-1-3-2); si no, DFC |
| `CF-L`/`CF-R`, `LCF`/`RCF` | DC con dos puntas, EXT con tres (3-4-3), MC detrás de un único punta (3-4-2-1, 4-4-1-1) |
| Resto | Grupo fijo del seed `espn_positions` |

Cada regla sale de cruzar casilla y formación con la posición de Understat 2025/26 de los mismos jugadores (por ejemplo, en el 4-2-3-1 `LM` es MC en el 96 % de los casos). La prueba final compara el grupo principal de cada jugador en 2026/27 (ESPN) con el de 2025/26 (Understat): coincide en el **89,8 %** de 767 jugadores. Como referencia, Understat coincide consigo mismo entre 2024/25 y 2025/26 en el 89,2 %: lo que queda son cambios reales de puesto. Antes de usar la formación, la concordancia de los mediocentros era del 47 %.

### De gold a la web: métricas y exportación

**Una fila por jugador.** `fct_player_season` separa los clubes de un jugador (148 tuvieron más de uno en 2025/26). La web necesita verlo una vez, así que `agg_player_season` repite la misma agregación sin el club. Las dos tablas comparten la macro `player_season_ctes`, y un test comprueba que suman lo mismo.

**Un catálogo de métricas.** El seed `metrics` es la única definición de cada métrica: numerador, exposición, posiciones a las que se aplica, si menos es mejor y sus textos. De él salen los cálculos y lo que enseña la web. Añadir una métrica es añadir una línea (y su columna en `int_player_season_metric`, si es nueva).

**Formato largo.** `fct_player_season_metric` tiene una fila por métrica, no una columna. Así, la contracción y los percentiles ([metodología](metodologia.md#2-contracción-bayesiana-empírica-pocos-minutos)) se escriben una vez para las 19.

**Exportación** (`uv run ffstats export`). La web será estática, así que lee JSON ya calculados de `data/web/`:

| Fichero | Contenido | Tamaño |
|---|---|---|
| `meta.json` | Temporadas, ligas, posiciones, clubes (nombre y camiseta) y catálogo de métricas | 19 KB |
| `players_2025.json`, `players_2026.json` | Todos los jugadores de la temporada, para buscador, comparador y dispersión | 1,7 y 1,1 MB (0,4 MB comprimido el de 2025) |
| `players/<id>.json` | La ficha de cada jugador: todas sus temporadas y su valor de mercado | 3.336 ficheros, 9 MB en total |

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

### Tests de calidad (169 en cada build)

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
| `assert_player_season_totals_match_clubs` | Juntar los clubes de un jugador no crea ni pierde minutos, goles o partidos |
| `assert_keeper_goals_assigned` | Al menos el 99,9 % de los goles sin penalti encajados tienen portero asignado (hoy, todos menos 2) |
| `assert_shrinkage_between_raw_and_mean` | La tasa contraída está entre la bruta y la media de la posición |
| `assert_percentiles_are_valid` | Percentiles estrictamente entre 0 y 100, de media 50, y solo con 450 minutos o más |
| `assert_espn_team_minutes_in_range` | Lo mismo que el primero, con los minutos calculados de ESPN |
| `assert_espn_goals_match_score` | Goles de los jugadores de ESPN + autogoles del rival = marcador |
| `assert_espn_formation_matches_lineup` | Cada alineación de ESPN tiene once titulares y una formación cuyas líneas suman 10 |
| `assert_espn_lf_rf_imply_front_three` | LF/RF solo aparecen junto a un F y sin pareja de delanteros |
| `assert_espn_crosswalk_minutes_coverage` | Al menos el 90 % de los minutos de ESPN tienen jugador cruzado con Transfermarkt (hoy, 94,4 %) |
| `assert_espn_minutes_match_sportmonks` | Los minutos de ESPN no se desvían de Sportmonks más de un 1 % en total ni 120 minutos en ningún jugador |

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
