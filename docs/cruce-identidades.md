# Cruce de identidades: Understat ↔ Transfermarkt

Código: [`src/ffstats/crosswalk.py`](../src/ffstats/crosswalk.py). Ejecución: `uv run ffstats crosswalk` (unos 10 segundos).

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
