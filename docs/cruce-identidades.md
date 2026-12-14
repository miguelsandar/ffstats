# Cruce de identidades entre fuentes

Dos cruces, uno por periodo:

- **2017/18 a 2025/26: Understat ↔ Transfermarkt**, partido a partido. Código: [`src/ffstats/crosswalk.py`](../src/ffstats/crosswalk.py).
- **2026/27 (temporada en curso): ESPN ↔ Transfermarkt y Sportmonks ↔ ESPN**, por fecha de nacimiento y nombre. Código: [`src/ffstats/crosswalk_current.py`](../src/ffstats/crosswalk_current.py). Ver [la sección de 2026/27](#temporada-en-curso-202627).

Los dos se ejecutan con `uv run ffstats crosswalk` (unos 15 segundos).

## Problema

Cada fuente identifica a partidos, clubes y jugadores con sus propios ids y nombres. Por ejemplo:

- "Kylian Mbappe-Lottin" (Understat) es "Kylian Mbappé" (Transfermarkt).
- "Atletico Madrid" es "Atlético de Madrid".

Para unir xG y xA (Understat) con posición, edad y valor de mercado (Transfermarkt) hace falta una tabla de equivalencias fiable.

## Método

Se cruza **de lo más seguro a lo más fino**. Cada paso usa lo que ya se ha resuelto en el anterior, y los nombres solo pesan dentro de un grupo muy pequeño.

1. **Partidos candidatos:** misma liga, temporada y marcador, con la fecha a ±1 día (la zona horaria puede mover un partido nocturno al día siguiente).
2. **Clubes por votación:** con los partidos que tienen un único candidato, cada nombre de club de Understat se asigna al `club_id` de Transfermarkt con el que más coincide.
3. **Partidos definitivos:** en liga, (temporada, local, visitante) identifica un partido sin ambigüedad.
4. **Jugadores, partido a partido:** dentro de cada partido y equipo (unos 14 jugadores por lado) se calcula una puntuación para cada pareja posible:
   $$s_{ij} = 0{,}6 \cdot \text{sim}_\text{nombre} + 0{,}3 \cdot \left(1 - \tfrac{\min(|\Delta \text{min}|,\,90)}{90}\right) + 0{,}1 \cdot \mathbb{1}[\text{goles y asistencias iguales}]$$
   La asignación uno a uno óptima se resuelve con el **algoritmo húngaro**. La similitud de nombre es `token_set_ratio` sobre nombres normalizados (sin tildes, ø→o, ı→i…). Las parejas con $s < 0{,}55$ no cuentan.
5. **Votación a lo largo de la carrera:** cada asignación de un partido es un voto. El id de Transfermarkt más votado es la pareja del jugador, y la **confianza** es la proporción de votos que recibe.

Estados resultantes:

| Estado | Regla | ¿Se usa? |
|---|---|---|
| `ok` | confianza ≥ 0,8 y ≥ 3 partidos | Sí |
| `pocos_partidos` | confianza ≥ 0,8, menos de 3 partidos | Sí |
| `duplicado_understat` | Varios ids de Understat apuntan al mismo jugador y **nunca coinciden en un partido**: es la misma persona con dos ids en Understat | Sí |
| `dudoso` | confianza < 0,8 | No, va a `revisar_jugadores.csv` |
| `conflicto` | Varios ids de Understat apuntan al mismo jugador **y coinciden en algún partido**: son personas distintas | No, va a revisión |

## Resultados (2 de diciembre de 2026, temporadas 2017/18 a 2025/26)

| Nivel | Resultado |
|---|---|
| Clubes | 153 de 153, todos con un 100 % de votos coincidentes |
| Partidos | 16.111 de 16.111, ninguno con más de 1 día de diferencia en la fecha |
| Jugadores | 7.700 en total: 6.711 `ok`, 978 `pocos_partidos`, 10 `duplicado_understat`, 1 `dudoso`, 0 `conflicto` |
| Cobertura | El **99,96 %** de los minutos jugados en Understat queda con un cruce aceptado (el 0,04 % restante son jugadores sin pareja: 372 apariciones sueltas) |

### Validación independiente

Los goles y los minutos **no se usan para decidir el cruce de una temporada completa**: solo son el 10 % y el 30 % de la puntuación de cada partido. Así que comparar los totales por temporada de ambas fuentes es una prueba objetiva de que el cruce es correcto. Sobre 23.683 temporadas de jugador cruzadas:

| Prueba | Resultado |
|---|---|
| Goles idénticos en la temporada | 99,53 % |
| Goles con diferencia de ±1 como mucho | 99,99 % |
| Correlación de minutos | 0,9999 |
| Diferencia relativa mediana de minutos | 0,57 % |
| Asistencias idénticas | 86,6 % *(esperable: cada fuente define "asistencia" a su manera)* |

Las pocas diferencias de goles que quedan (por ejemplo, Luis Suárez en 2018/19: 21 frente a 19) corresponden al mismo jugador en ambas fuentes. Son discrepancias de las fuentes (autogoles atribuidos o correcciones posteriores), no errores del cruce.

## Salidas

En `data/silver/crosswalk/`:

- `clubs.parquet`: nombre en Understat → `club_id`.
- `games.parquet`: `fixture_id` → `game_id`.
- `players.parquet`: `understat_id` → `tm_id`, con confianza, estado y `accepted`.
- `player_votes.parquet`: cada voto partido a partido, para auditar.
- `revisar_jugadores.csv`: casos no aceptados para revisión manual.

## Temporada en curso (2026/27)

### Problema

En 2026/27 no hay partidos en común entre fuentes: Transfermarkt está congelado desde julio de 2026, así que el método partido a partido no sirve. Las fuentes de la temporada son:

- **ESPN**: alineaciones, minutos y estadísticas básicas de cada partido (fuente principal).
- **Sportmonks**: la foto que se bajó de xGTables el 2 de diciembre de 2026 (ver [fase0-fuentes.md](fase0-fuentes.md#xgtablesio)). Se usa para validar.
- **Transfermarkt**: identidad, posición, edad y valor de mercado (de julio de 2026).

Lo que sí identifica a una persona en ESPN y en Transfermarkt es su **fecha de nacimiento**.

### Método

1. **Jugadores ESPN ↔ Transfermarkt** por fecha de nacimiento y parecido de nombre (`token_set_ratio` sobre nombres normalizados). Asignación uno a uno, de mayor a menor puntuación:
   - misma fecha y nombre ≥ 0,8 → `fecha_y_nombre`;
   - fecha a ±1 día (zona horaria o errata) y nombre ≥ 0,9 → `fecha_aprox_y_nombre`.
2. **Clubes ESPN ↔ Transfermarkt.** Cada jugador cruzado vota por su club de Transfermarkt (el de julio). Si un club se lleva al menos la mitad de los votos y 5 o más, gana. Si no (los 16 equipos recién ascendidos o con mucho cambio de plantilla), decide el nombre: se busca entre todos los clubes que menciona Transfermarkt (plantillas, traspasos, valoraciones), sin filiales ni juveniles, con el nombre visible de ESPN y el de su slug (`esp.deportivo_coruna` → Deportivo de La Coruña).
3. **Pases de respaldo**, ya con los clubes:
   - misma fecha, nombre entre 0,5 y 0,8 y mismo club → `fecha_nombre_club` (nombres muy distintos en cada fuente);
   - sin fecha en alguna fuente o fechas del mismo año, nombre ≥ 0,85 y mismo club → `nombre_club`.
4. **Sportmonks ↔ ESPN.** Equipos dentro de cada liga por nombre (30 %) y, sobre todo, por plantilla compartida (70 %): "Olympique Lyonnais" y "Lyon" apenas se parecen, sus jugadores sí. Después, jugadores por nombre dentro de cada pareja de equipos. Las dos asignaciones usan el algoritmo húngaro. Un jugador que cambió de club sale en Sportmonks una vez por club; en ESPN cuenta en todos los equipos con los que ha jugado, y al final se asigna uno a uno por jugador.

Quien no se cruza conserva su propia clave `es-<id de ESPN>` en gold, sin mezclarse con nadie.

### Resultados (9 de diciembre de 2026, 656 partidos)

| Método | Jugadores | Minutos de la temporada |
|---|---|---|
| `fecha_y_nombre` | 2.525 | 93,18 % |
| `fecha_aprox_y_nombre` | 6 | 0,12 % |
| `fecha_nombre_club` | 21 | 0,57 % |
| `nombre_club` | 67 | 0,48 % |
| `sin_cruce` | 482 | 5,65 % |

Clubes: 96 de 96 (80 por votos y 16 por nombre). Sportmonks → ESPN: 96 equipos y 2.312 de 2.318 jugadores.

Los minutos sin cruzar se concentran en equipos recién ascendidos cuyos jugadores no están en el dataset de Transfermarkt, que solo tiene primeras divisiones: Málaga (61 % de sus minutos), Troyes (59 %), Paderborn (58 %), Elversberg (48 %) y Le Mans (34 %). Es un límite de la fuente, no del método. Cuatro de esos clubes (Elversberg, Racing, Coventry y Le Mans) tampoco están en la tabla de clubes de Transfermarkt: `dim_club` los añade con su id y su nombre.

### Validación independiente

Señales que **no** se usan para cruzar:

| Prueba | Resultado |
|---|---|
| Nacionalidad igual en ESPN y Transfermarkt (`fecha_y_nombre`, 2.513 jugadores) | 98,7 % *(el resto, dobles nacionalidades: Francia/Costa de Marfil, Inglaterra/Irlanda…)* |
| Minutos de ESPN frente a Sportmonks (2.312 jugadores, partidos anteriores a la foto) | Correlación 1,000; error total 0,08 %; 99,3 % de los jugadores a ≤ 10 minutos; peor caso, 93 minutos |
| Goles idénticos ESPN/Sportmonks | 99,5 % |
| Partidos jugados idénticos ESPN/Sportmonks | 99,9 % |

La comparación con Sportmonks valida a la vez el cruce y el **cálculo de minutos** de ESPN (titularidad, cambios y rojas, sin añadido), porque Sportmonks los mide por su cuenta. Los tests `assert_espn_minutes_match_sportmonks` y `assert_espn_crosswalk_minutes_coverage` vigilan que siga así en cada build.

### Salidas

En `data/silver/crosswalk/`:

- `espn_players.parquet`: `espn_player_id` → `tm_player_id`, con método, puntuación de nombre y si coincide la nacionalidad.
- `espn_clubs.parquet`: equipo de ESPN → club de Transfermarkt, con método y votos.
- `sportmonks_players.parquet` y `sportmonks_clubs.parquet`: Sportmonks → ESPN.
- `revisar_jugadores_espn.csv`: jugadores no cruzados por `fecha_y_nombre`, para revisar.
