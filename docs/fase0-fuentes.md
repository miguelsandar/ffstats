# Fase 0: prueba de fuentes de datos

Pruebas hechas el 2 de diciembre de 2026 con los scripts de `scripts/spikes/`. Los resultados completos se guardan en `data/fase0/*.json` (no se suben a git).

## Resumen

| Fuente | Estado | Qué aporta de verdad |
|---|---|---|
| **xGTables.io** (Understat + Sportmonks) | ⚠️ Archivo sí; temporada en curso ya no (desde el 8 de diciembre de 2026) | **Archivo 2017/18 a 2025/26**: datos completos de Understat por jugador y temporada, por partido y por tiro (405.363 tiros con coordenadas). **2026/27** (Sportmonks): solo la foto bajada el 2 de diciembre, cuando estaba permitido |
| **Transfermarkt datasets** | ⚠️ Congelado el 6 de julio de 2026 | Hasta 2025/26 completa: plantillas, posiciones, edades, partidos y valores de mercado (hasta junio de 2026). **Nada de 2026/27** |
| **StatsBomb Open Data** | ✅ Funciona | 4.235 partidos, unos **15 millones de eventos**, 16 GB de JSON (12,8 de eventos y 3,2 de datos 360) |
| **ESPN** (API pública no documentada) | ✅ Funciona | 2026/27 en las **10 ligas**, incluidas Segunda y Championship. Estadísticas básicas por jugador y partido |
| **Understat** | ❌ Caído | Página de mantenimiento al menos desde el 13 de noviembre de 2026 (según el Wayback Machine). También falló el 1 de octubre, así que es intermitente |
| **FBref** | ❌ Bloquea peticiones automáticas (403) | Desde enero de 2026 solo tiene estadísticas básicas |
| **API-Football** | ⚠️ El plan gratuito solo da 2022 a 2024 | Pases, pases clave, entradas, intercepciones, bloqueos, duelos, regates, faltas, nota y minutos, en las **10 ligas**. Pero gratis solo de 2022/23 a 2024/25 |

## Detalle por fuente

### xGTables.io

- Mantenida por Neil Mac (Sharp Side Soccer). Sin relación con Understat.
- `robots.txt` permite todo. Su página `/data/` invita al uso automatizado: hay que seguir los enlaces CSV del directorio `/data/index.json`. Es gratis, sin cuenta ni límite de descargas declarado.
- **Condiciones:** no publica términos ni licencia. Pide citar a Understat como fuente del archivo y muestra "Data provided by Sportmonks" en la temporada actual. Para retiradas de datos ofrece el correo `data@xgtables.io`.
- **2026/27** (`/data/v1/<liga>/2026/players.csv`): `player_id, player, club, appearances, minutes, goals, assists, shots, xg, xg_per_90`. No incluye xA, pases clave ni posición.
- **Archivo** (`/history/<liga>/<año>/`):
  - `players.csv`: posición, minutos, goles, asistencias, tiros, pases clave, xG, xA, npxG, xGChain, xGBuildup, tarjetas.
  - `appearances.csv`: lo mismo, partido a partido.
  - `shots.csv`: coordenadas x/y, xG de Understat, situación, tipo de tiro, asistente y acción previa.
- ⚠️ El xG de 2026/27 (Sportmonks) y el del archivo (Understat) son **modelos distintos**: no se comparan directamente.
- **Cambio del 8 de diciembre de 2026.** xGTables cambió sus condiciones: los datos de 2026/27 ya no se pueden descargar y pide que no se recojan de forma automática. El directorio `/data/index.json` devuelve 404. El archivo de Understat sigue disponible. En consecuencia:
  - el pipeline ya no descarga la temporada en curso de xGTables, solo el archivo;
  - la foto del 2 de diciembre (bajada cuando estaba permitido) se conserva congelada y se usa en local para validar los minutos y goles de ESPN ([cruce-identidades.md](cruce-identidades.md#temporada-en-curso-202627));
  - antes de mostrar cifras de Sportmonks en la web pública hay que revisar su licencia (fase 2): son datos comerciales.

### Transfermarkt datasets

| Liga | En el dataset | Último partido | Jugadores 2025/26 | Jugadores 2026/27 |
|---|---|---|---|---|
| LaLiga, Premier, Serie A, Bundesliga, Ligue 1 | Sí | Mayo de 2026 | 610-826 por liga | 0 |
| Liga Portugal, Eredivisie, Jupiler Pro League | Sí | Mayo de 2026 (Bélgica: marzo) | 567-645 | 0 |
| LaLiga Hypermotion, Championship | **No** (el dataset solo incluye primeras divisiones) | — | — | — |

El autor anunció que el scraper dejó de funcionar a mediados de julio de 2026 y que no hay fecha para reanudarlo ([discusión #383](https://github.com/dcaribou/transfermarkt-datasets/discussions/383)). Para 2025/26 sigue siendo muy bueno. Para 2026/27 faltan los fichajes del verano y los valores posteriores al Mundial.

### StatsBomb Open Data

- 4.235 partidos con eventos y una media de unos 3.550 eventos por partido (calculada con una muestra), lo que da unos 15 millones de eventos. 426 partidos tienen además datos 360.
- Temporadas de nuestras ligas: LaLiga de 2004/05 a 2020/21 (solo partidos del Barça), las 5 grandes en 2015/16, Bundesliga 2023/24 y Ligue 1 2021/22 y 2022/23.
- Confirmado: es la parte del proyecto con volumen de verdad (16 GB).

### ESPN

- Responde para la temporada 2026/27 en las 10 ligas del registro. Desde el 8 de diciembre de 2026 es la **fuente principal de la temporada en curso**.
- Endpoints usados: `teams` y `teams/{id}/roster` (plantillas, con fecha de nacimiento y nacionalidad), `scoreboard?dates=AAAAMM` (partidos de un mes; los rangos de fechas dan 400) y `summary?event={id}` (alineación, formación, cambios, tarjetas y estadísticas de cada partido).
- Los minutos no vienen dados: se calculan con titularidad, cambios y rojas (validados contra Sportmonks: error total del 0,08 %).
- Estadísticas por jugador y partido: apariciones, goles, asistencias, tiros, tiros a puerta, faltas cometidas y recibidas, fueras de juego, tarjetas, paradas, goles encajados y tiros recibidos. Incluye titularidad y cambios.
- No tiene xG, pases ni acciones defensivas.
- Es una API **no documentada**: sin garantía de estabilidad y con condiciones de uso poco claras. Usarla poco, con caché y solo para el proyecto personal.

### API-Football

Probado con la clave gratuita (6 peticiones de 100):

- Al pedir 2025 o 2026, la API responde literalmente: *"Free plans do not have access to this season, try from 2022 to 2024."*
- En **2024** (2024/25) funciona en las 10 ligas del registro. Los ids de `config/leagues.toml` son correctos y todas tienen `players: true` y estadísticas por jugador y partido.
- `/players` pagina de 20 en 20. En LaLiga 2024 son 53 páginas, unas 1.060 fichas porque incluye a toda la plantilla.
- Campos por jugador y temporada:
  - `games`: minutos, posición, nota.
  - `shots`, `goals`: incluye asistencias y paradas.
  - `passes`: total, clave, precisión.
  - `tackles`: entradas, bloqueos, intercepciones.
  - `duels`: totales, ganados.
  - `dribbles`: intentos, completados, regateado.
  - `fouls`, `cards`, `penalty`.
  - No tiene xG.

**Coste de una descarga completa**: unas 50 páginas por liga y temporada. 10 ligas × 5 temporadas (2022/23 a 2026/27) son unas 2.500 peticiones.

### Tarifas de las alternativas de pago

Consultadas el 2 de diciembre de 2026. La web de API-Football bloquea la lectura automática, así que sus precios vienen de comparativas de otros proveedores (Highlightly y TheStatsAPI). Confírmalos en su web antes de pagar.

| Proveedor | Plan | Precio | Límite | Notas |
|---|---|---|---|---|
| **API-Football** | Pro | **19 $/mes** | 7.500 peticiones/día | Mismos campos que arriba. Prepago sin renovación automática según Highlightly (sin confirmar en su web). Sin xG |
| API-Football | Ultra / Mega | 29 $ / 39 $ al mes | 75.000 / 150.000 | Innecesario para este proyecto |
| Sportmonks | Starter | 29 €/mes (24 € en anual) | 5 ligas, 2.000 llamadas/hora | xG es un extra (~24 €/mes). Prueba de 14 días. Cancelable cualquier mes (dato de su propia web). No confirma entradas o intercepciones por jugador |
| TheStatsAPI | Starter | 50 $/mes | 100.000 peticiones/mes | Incluye xG y xA. 10 años de histórico. No confirma métricas defensivas |
| football-data.org | Deep Data | 29 €/mes | — | Sin estadísticas detalladas por jugador |

## Conclusiones

1. **Ninguna fuente gratuita da métricas defensivas y de pase de 2025/26 ni de 2026/27.** API-Football las da gratis solo de 2022/23 a 2024/25. Su plan Pro (19 $/mes) es la opción más barata y completa: con un solo mes se descargan 5 temporadas de 10 ligas en un día.
2. **La temporada completa más rica es 2025/26**: Understat (vía xGTables) más Transfermarkt cubren las 5 grandes con xG, xA, xGChain, xGBuildup, pases clave, posición, edad y valor de mercado.
3. **2026/27 se sigue semanalmente con ESPN** (minutos, goles, asistencias, tiros, faltas…), sin xG. *Actualizado el 9 de diciembre de 2026:* xGTables ya no permite recoger la temporada en curso, así que su foto del 2 de diciembre queda congelada como validación.
4. **El laboratorio sale más rico de lo previsto**: 405.000 tiros de Understat para entrenar el modelo de xG, más 15 millones de eventos de StatsBomb.

Propuesta de ajuste del plan: [PROYECTO.md, sección 3](../PROYECTO.md#3-la-realidad-de-los-datos-en-2026).
