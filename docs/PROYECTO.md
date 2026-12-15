# FFStats: definición del proyecto

> Web para analizar, clasificar y comparar futbolistas a partir de datos, pensada para usarla con amigos y para enseñar en un CV lo que sé de ingeniería de datos y machine learning. No es un producto comercial.

Documento redactado el 2 de diciembre de 2026. Las decisiones ya tomadas están en la sección 13.

---

## 1. Resumen

FFStats tiene dos partes (ajustadas tras la [prueba de fuentes de la fase 0](fase0-fuentes.md)):

1. **Web** con jugadores de las 5 grandes ligas:
   - **Temporada de referencia 2025/26**, la última completa y con los datos más ricos. Sobre ella se calculan los percentiles, los roles detectados automáticamente y los jugadores similares.
   - **Temporada en curso 2026/27**, actualizada cada semana con menos métricas. Sirve para ver quién está en forma y para los juegos con amigos.
   - **Histórico 2017/18 a 2025/26** para ver cómo ha evolucionado cada jugador.
2. **Laboratorio de volumen:** 15 millones de eventos de StatsBomb (cada pase, tiro o presión) y 405.000 tiros de Understat. Sirve para practicar procesamiento de datos grandes, entrenar un modelo de xG propio y hacer visualizaciones sobre el campo.

Todo el procesamiento ocurre fuera de línea, en un pipeline en Python y SQL que se actualiza cada semana. La web es estática y consume los resultados ya calculados. Solo los juegos necesitan una base de datos en línea.

## 2. Objetivos y no objetivos

**Objetivos**
- Aprender cómo se construye hoy un proyecto de datos de principio a fin: ingesta, lago de datos por capas, modelado dimensional, calidad de datos, ML, despliegue y automatización.
- Hacer una web divertida y fácil de usar para mí y mis amigos.
- Que el repositorio, el README y la web publicada sirvan como portfolio.

**No objetivos**
- Datos en directo o minuto a minuto.
- Cubrir 100+ ligas como scoutingstats.ai.
- Monetizar, o hacer scraping agresivo de webs que lo prohíben (Sofascore, FotMob).

## 3. La realidad de los datos en 2026

Desde enero de 2026 **FBref ya no publica estadísticas avanzadas** (xG, pases progresivos, acciones que generan tiro…), porque Opta dejó de cedérselas. La fase 0 encontró además dos problemas: **Understat está caído** desde noviembre de 2026 y **el dataset de Transfermarkt está congelado** desde julio de 2026. El detalle está en [docs/fase0-fuentes.md](fase0-fuentes.md).

| Fuente | Qué aporta | Periodo | Uso en FFStats | Precauciones |
|---|---|---|---|---|
| **xGTables.io**, archivo de Understat | xG, xA, npxG, xGChain, xGBuildup, pases clave, tiros, posición. Por temporada, por partido y por tiro (405.000 tiros con coordenadas) | 2017/18 a 2025/26, 5 grandes | Núcleo de la temporada de referencia, histórico y modelo de xG | Citar a Understat. El archivo ya no se actualiza |
| **xGTables.io**, temporada en curso | Goles, asistencias, tiros, minutos y xG por jugador | Foto del 2 de diciembre de 2026, congelada | Validación de los minutos y goles de ESPN | Desde el 8 de diciembre de 2026 no permite recogerla de forma automática. Su xG (Sportmonks) es otro modelo. Revisar la licencia antes de publicar sus cifras (fase 2) |
| **Transfermarkt datasets** (`dcaribou`, CC0) | Plantillas, posición, edad, partidos, **histórico de valor de mercado**, traspasos | Hasta julio de 2026 (congelado) | Identidad, posición, edad y valor en la temporada de referencia | Sin 2026/27. Solo primeras divisiones |
| **ESPN** (API no documentada) | Por jugador y partido: alineación y formación, minutos (calculados), goles, asistencias, tiros, tiros a puerta, faltas, tarjetas, paradas | 2026/27, las 10 ligas del registro | **Fuente principal de la temporada en curso** y ligas de nivel 2 | Sin garantías: poco volumen y caché (cada partido se baja una vez) |
| **API-Football** | Pases, pases clave, entradas, intercepciones, duelos, regates, nota | Gratis: 2022/23 a 2024/25 (100 peticiones/día). Plan Pro (19 $/mes): todas las temporadas | Métricas defensivas y de pase, 10 ligas. Pendiente de decidir (ver [tarifas](fase0-fuentes.md#tarifas-de-las-alternativas-de-pago)) | Límite diario → ingesta incremental |
| **StatsBomb Open Data** | **Eventos** con coordenadas: 4.235 partidos, unos 15 millones de eventos, 16 GB | Torneos y temporadas pasados | Laboratorio de volumen, mapas sobre el campo | Atribución obligatoria |

**Por qué 2025/26 es la temporada de referencia.** Es la última con todo: métricas avanzadas de Understat más posición, edad y valor de Transfermarkt. Los roles y la similitud necesitan métricas completas y estables, y eso hoy no existe gratis para 2026/27. Cuando se pueda (por ejemplo si API-Football lo permite), se recalcularán con la temporada en curso.

**Ligas.** Las 5 grandes son el núcleo. Liga Portugal, Eredivisie, Jupiler Pro League, LaLiga Hypermotion y Championship ya están en el registro (`config/leagues.toml`) como **nivel 2**. No entran en el MVP, por un motivo:

- Añadirlas apenas cuesta código, porque el pipeline recorre el registro: una liga más es un bloque más en el fichero.
- Lo que cuesta son **los datos**. Para ellas no hay xG gratis, y Transfermarkt no tiene LaLiga Hypermotion ni Championship. Hoy solo tendrían estadísticas básicas de ESPN y quedarían como ligas de segunda en comparaciones y similitud.

Se activan en la fase 6, o antes si se contrata API-Football Pro. Su ficha mostrará solo las métricas que existan y los percentiles se calcularán dentro de cada liga.

## 4. ¿Esto es big data?

Para ser honestos, **no en el sentido estricto** (terabytes en un clúster). El laboratorio de StatsBomb son 4.235 partidos, unos 15 millones de eventos y 16 GB de JSON (medido en la fase 0). Es suficiente para que haga falta lo que se usa con big data de verdad:

- formatos columnares (Parquet) y procesamiento fuera de memoria;
- arquitectura por capas *bronze → silver → gold* (la de los *lakehouses*);
- comparar motores con medidas reales: pandas vs Polars vs DuckDB, y Spark como extra opcional.

En el CV se puede decir con propiedad *"pipeline de datos sobre más de N millones de eventos"* y explicar por qué no hizo falta un clúster. Saber elegir la herramienta según el volumen también es una competencia que se valora.

## 5. Arquitectura y stack

```mermaid
flowchart LR
  subgraph F["Fuentes"]
    XG["xGTables.io<br/>Understat 17-26 + 26/27"]
    TM["Transfermarkt datasets<br/>congelado jul. 2026"]
    ES["ESPN<br/>26/27, semanal"]
    AF["API-Football<br/>pendiente"]
    SB["StatsBomb Open Data<br/>15 M eventos"]
  end
  subgraph P["Pipeline Python · GitHub Actions semanal"]
    B[("Bronze<br/>crudo, por fecha")]
    S[("Silver<br/>Parquet limpio")]
    G[("Gold<br/>DuckDB · modelo en estrella")]
    ML["ML<br/>roles · similitud · xG"]
  end
  subgraph W["Web"]
    WEB["Next.js estático<br/>GitHub Pages"]
    SUP[("Supabase<br/>usuarios y juegos")]
  end
  XG & TM & ES & AF & SB --> B --> S -->|dbt| G --> ML
  G -->|exporta Parquet/JSON| WEB
  ML --> WEB
  WEB <--> SUP
```

| Capa | Herramienta | Por qué |
|---|---|---|
| Lenguaje de datos | **Python 3.12 + SQL** | Lo que se usa en ingeniería de datos y ML (ver 5.1) |
| Gestión del proyecto | `uv`, `ruff`, `pytest`, pre-commit | Ya usas ruff y pytest en PadelVision |
| Ingesta | `httpx`, `statsbombpy`, descarga del dataset de Transfermarkt | Scripts idempotentes que guardan lo crudo con la fecha de extracción |
| Almacenamiento | Parquet + **DuckDB** | Almacén analítico en un solo fichero, sin servidor y muy rápido |
| Transformación | **dbt** (`dbt-duckdb`) | Modelos SQL versionados, tests de calidad y documentación generada. Es la herramienta estándar del "analytics engineering" |
| Procesamiento de eventos | **Polars** / DuckDB | Rápidos y fuera de memoria. Sobre ellos se hace el benchmark |
| ML | scikit-learn (PCA, GMM, k-NN, regresión logística, gradient boosting), UMAP | Clustering, similitud y modelo supervisado de xG |
| Exploración | Jupyter o marimo, `mplsoccer` | Prototipar análisis y gráficos de campo |
| Orquestación | GitHub Actions (cron semanal) | Gratis. Dagster como mejora opcional |
| Web | **Next.js + TypeScript + Tailwind** | React es el framework más pedido. Exportación estática y despliegue gratuito |
| Gráficos | SVG propio con React | Los jugadores se dibujan como chapas ([diseño](web.md)), y eso no lo da una librería. Sin dependencias que descargar |
| Usuarios y juegos | **Supabase** (PostgreSQL + autenticación) | Plan gratuito. Ya conoces PostgreSQL |
| Hosting | **GitHub Pages**, desde la rama `gh-pages` con la web ya construida (los datos no están en el repositorio). Cloudflare Pages si se queda corto | 0 € |

### 5.1 ¿Es Python el lenguaje adecuado si "es ineficiente"?

Sí. La crítica es cierta para **bucles escritos en Python puro**, pero en un proyecto de datos Python solo coordina el trabajo. El cálculo pesado lo hacen motores compilados: DuckDB (C++), Polars (Rust), NumPy y scikit-learn (C/Cython), Spark (JVM). Un `GROUP BY` sobre 10 millones de eventos en DuckDB tarda segundos, se lance desde Python o desde otro lenguaje.

Además, Python + SQL es la combinación más pedida en ofertas de data engineer, data scientist y ML engineer, y el ecosistema de fútbol (statsbombpy, mplsoccer, soccerdata) está en Python. La web irá en **TypeScript**, porque es lo que entiende el navegador. Así el proyecto enseña tres lenguajes con un uso claro cada uno.

Para comprobarlo con datos, la fase 5 incluye un benchmark: el mismo cálculo con bucle en Python, pandas, Polars y DuckDB.

## 6. Modelo de datos (capa gold)

El diseño se basa en lo visto en Almacenes y Minería de Datos: esquema en estrella, SCD tipo 2 y agregaciones OLAP. Se implementa con herramientas actuales (dbt + DuckDB) en lugar de Pentaho y Mondrian. Detalle, diagrama, tests y validación en [docs/arquitectura-datos.md](arquitectura-datos.md).

Implementado (fase 1):

- `dim_player`: un jugador por `player_key` (`tm-<id>` si el cruce con Transfermarkt está aceptado, `us-<id>` si no).
- `dim_player_history`: **SCD tipo 2** con club y valor de mercado en cada revisión de Transfermarkt. Responde a "¿qué valía y dónde jugaba cuando hizo esa temporada?".
- `dim_club`, `dim_league`, `dim_season`.
- `fct_player_match`: grano jugador × partido, de Understat (minutos, posición, goles, xG, npxG, xA, xGChain, xGBuildup).
- `fct_team_match`: grano equipo × partido (goles, puntos, xG a favor y en contra).
- `fct_shot`: un tiro por fila con coordenadas, distancia y ángulo, y xG de Understat (404.000 filas, sin autogoles).
- `fct_player_season`: grano jugador × temporada × liga × club, con el grupo posicional de la temporada.
- `mart_player_season_stats`: tabla ancha para la web con métricas por 90 y valor de mercado al cierre de la temporada.

Pendiente en fases posteriores:

- Hechos de ESPN (2026/27) y, si se confirma, de API-Football.
- `fct_event` (laboratorio StatsBomb).
- Marts de modelado: `mart_player_profile` (percentiles por posición con contracción bayesiana), `mart_similarity` (vecinos más cercanos) y `mart_roles` (probabilidad de cada rol).

**Cruce de identidades entre fuentes (entity resolution):** el mismo jugador tiene un id distinto en Transfermarkt, Understat, Sportmonks (xGTables 2026/27), ESPN, API-Football y StatsBomb. Se cruzan con el nombre normalizado y comparación aproximada, el equipo, la temporada y la fecha de nacimiento cuando existe. Los casos dudosos van a una tabla de revisión manual. Es uno de los problemas más reales y más valorados de la ingeniería de datos.

## 7. Funcionalidades

| # | Función | Fase | Necesita backend |
|---|---|---|---|
| 1 | **Buscador** con filtros: liga, posición, edad, minutos, valor y cualquier métrica por 90 | MVP | No |
| 2 | **Ficha de jugador**: datos básicos, evolución del valor de mercado, percentiles frente a su posición, radar o *pizza chart* | MVP | No |
| 3 | **Comparador** de 2-3 jugadores (radares superpuestos y tabla) | MVP | No |
| 4 | **Dispersión** de dos métricas cualesquiera (p. ej. xG/90 vs xA/90), con jugadores destacados | MVP | No |
| 4b | **Temporada en curso** (2026/27): tabla semanal de goles, xG, asistencias y minutos | MVP | No |
| 4c | **Evolución** de un jugador temporada a temporada (2017/18 a 2025/26) | 3 | No |
| 5 | **Jugadores similares**, con filtros de edad y valor ("un Pedri más barato") y una explicación de en qué se parecen | 3 | No |
| 6 | **Roles automáticos** con pertenencia parcial (p. ej. 70 % pivote organizador / 30 % box-to-box) | 3 | No |
| 7 | **Adivina el jugador** diario, al estilo Wordle con pistas estadísticas y resultado para compartir por WhatsApp | 4 | No (mismo jugador para todos según la fecha) |
| 8 | **Duelos "¿quién es mejor?"** con votos del grupo y ranking Elo/Bradley-Terry frente al ranking del modelo | 4 | Sí (Supabase) |
| 9 | **Laboratorio**: mapas de tiros, pases y calor sobre el campo, y xG propio frente al de StatsBomb | 5 | No |
| 10 | **Draft / once ideal con presupuesto**, puntuado con el rendimiento real de cada jornada | 6 (opcional) | Sí |
| 11 | **Chollos**: modelo de valor de mercado y jugadores infravalorados, con explicación SHAP | 6 (opcional) | No |

## 8. Analítica y machine learning

Todas las definiciones (fórmulas, criterios de elección y pruebas de validación) están en **[docs/metodologia.md](metodologia.md)**. Principio: todo se decide con los datos y se valida con pruebas objetivas. Nada depende de opiniones.

**Métricas base.** Todo por 90 minutos, con **contracción bayesiana empírica**: las tasas de jugadores con pocos minutos se acercan a la media de su grupo, con una fuerza estimada de los propios datos. Los percentiles se calculan **dentro de cada grupo de posición** (POR, DFC, LAT, MC, EXT, DC).

**Roles (clustering, no supervisado).**
1. Por cada grupo de posición: gaussianización por rangos y PCA, con el número de componentes elegido por análisis paralelo de Horn.
2. **Gaussian Mixture Models**, que dan pertenencia parcial en vez de una etiqueta única. El número de roles se elige minimizando el BIC.
3. El nombre de cada rol sale automáticamente de las métricas que más destacan en su centroide.
4. **Validación objetiva:** estabilidad bootstrap (Jaccard ≥ 0,75) y **estabilidad temporal** (un jugador que sigue en el mismo equipo mantiene su rol de una temporada a otra, frente a una línea base aleatoria).

**Similitud.** Distancia en el espacio PCA blanqueado (equivale a Mahalanobis). La web muestra las 3 métricas que más acercan y más separan a los dos jugadores. **Validación objetiva: test de autorrecuperación.** Buscando el perfil de un jugador en la temporada $s$, el sistema debe encontrarse a sí mismo entre todos los perfiles de $s+1$. Se mide el acierto top-1/top-5 frente al azar, y ese mismo test elige las métricas y la distancia.

**Modelo de xG propio (supervisado, laboratorio).** Con los 405.000 tiros de Understat: distancia, ángulo, parte del cuerpo, situación y acción previa. Después se comprueba con los tiros de StatsBomb, que añaden la presión del rival. Regresión logística como referencia y gradient boosting después. Se evalúa con AUC, Brier score y curva de calibración, y se compara con el xG de Understat y de StatsBomb. Es un ejercicio clásico, muy bueno para entrevistas.

**Nota global.** Los pesos de cada métrica salen de una **regresión ridge** sobre unas 880 temporadas de equipo: cuánto explica cada métrica la diferencia de xG del equipo (idea del *Box Plus-Minus* del baloncesto). Se valida con $R^2$ fuera de muestra y con la estabilidad de la nota entre temporadas.

## 9. Papel de tus amigos (expertos en fútbol, sin conocimientos de informática)

Decisión del 2 de diciembre de 2026: **el modelo no depende de su opinión.** Roles, pesos y similitud se definen y validan matemáticamente (sección 8). Tus amigos aportan donde el criterio humano no sustituye a los datos:

- **Contraste a ciegas final (opcional):** detectar errores groseros. No cambia ningún parámetro.
- **Revisión de cruces dudosos** entre fuentes ("¿este Rodrigo es el del Betis o el del Celta?").
- **Diseño de los juegos** y beta testing de la web.

## 10. Qué puedes reutilizar

| Recurso | Uso |
|---|---|
| Conceptos de la asignatura (estrella, SCD2, ETL, OLAP, clustering) | Se aplican directamente en las secciones 6 y 8 |
| **Docker** | Supabase en local (`supabase start`) y Spark opcional (ya tienes la imagen `hdfs-base`) |
| **Tableau Desktop** (licencia vigente) | Exploración rápida de los Parquet/CSV. Opcional: un dashboard complementario en Tableau Public |
| **Figma** | Bocetos de la web; tus amigos pueden comentarlos |
| **Excel** | Hojas de etiquetado y validación para tus amigos |
| **IntelliJ / JetBrains** | Si tienes licencia de estudiante, incluye DataGrip (consultar DuckDB/Postgres) y PyCharm Pro |
| **GitHub** (`gh` ya instalado) | Repositorio, Actions y, si lo solicitas, GitHub Student Developer Pack (Copilot, dominio gratuito, créditos). Revisa las condiciones actuales |
| **Obsidian** | Diario de decisiones (ADRs) y notas de aprendizaje |
| AWS Learner Lab | **No** recomendado para alojar la web: es temporal y está ligado a la asignatura |

## 11. Plan por fases (5-8 h/semana, unos 5 meses)

El calendario es orientativo: inicio en diciembre de 2026, retraso previsto por exámenes en enero y final hacia mayo de 2027.

| Fase | Semanas | Entregable | Aprendes |
|---|---|---|---|
| **0. Base y prueba de fuentes** | 1-2 | ✅ Repo con uv/ruff/pytest/CI y registro de ligas. ✅ Prueba de 6 fuentes ([resultados](fase0-fuentes.md)). ✅ API-Football probado (gratis solo de 2022 a 2024). ✅ [Metodología matemática](metodologia.md). Pendiente: cuaderno exploratorio | Configuración profesional, evaluación de fuentes |
| **1. Pipeline** | 3-6 | ✅ Ingesta a bronze y silver (Parquet) de xGTables y Transfermarkt con `uv run ffstats run`. ✅ [Cruce de identidades](cruce-identidades.md) Understat ↔ Transfermarkt (99,96 % de los minutos, validado con goles al 99,5 %). ✅ [Capa gold con dbt](arquitectura-datos.md): esquema en estrella, `dim_player_history` SCD2 y tests de calidad (npxG validado contra Understat: correlación 1,000). ✅ Temporada 2026/27 con ESPN: 656 partidos, minutos calculados y validados contra Sportmonks (error total 0,08 %), [cruce por fecha de nacimiento](cruce-identidades.md#temporada-en-curso-202627) (94 % de los minutos). 169 tests de calidad en total | Ingeniería de datos, modelado dimensional, calidad |
| **2. MVP web** | 7-10 | ✅ Corrección por pocos minutos y percentiles por posición, validados con temporadas reservadas ([metodología](metodologia.md)), y exportación a JSON. ✅ Web con mapa, buscador, ficha y comparador ([diseño](web.md)), publicada en [GitHub Pages](https://miguelsandar.github.io/ffstats/). Pendiente: actualización semanal con GitHub Actions. Amigos usándola | Next.js, TypeScript, visualización, despliegue, CI/CD |
| **3. ML: roles y similitud** | 11-14 | GMM por posición validado con pruebas objetivas ([metodología](metodologia.md)) y revisión final a ciegas de los amigos, buscador de similares en la web | ML no supervisado, validación de modelos |
| **4. Juegos** | 15-16 | Adivina el jugador (estático) y Duelos (Supabase + Elo) | Autenticación, Postgres gestionado, producto |
| **5. Laboratorio StatsBomb** | 17-20 | Ingesta de los eventos, benchmark de motores, modelo xG propio, mapas en la web | Procesamiento de volumen, ML supervisado |
| 6. Extras (opcional) | — | Draft con presupuesto, modelo de chollos con SHAP, Dagster, Spark, ligas femeninas | Lo que más te apetezca |

**Regla de oro:** cada fase termina con algo **publicado y usable**. Si una fase se alarga, se recorta su alcance y no se retrasa la publicación.

## 12. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El plan gratuito de API-Football no cubre 2025/26 ni 2026/27 (**confirmado**) | Roles de defensas y mediocentros más pobres | Roles sobre las métricas disponibles. La parte defensiva se valida con 2022/23 a 2024/25 gratis, o se paga un mes de Pro (19 $) para tener las temporadas actuales |
| xGTables desaparece o cambia el formato (lo mantiene una sola persona) | Sin xG de 2026/27 (**ocurrido** el 8 de diciembre de 2026: ya no permite recoger la temporada en curso) | Copias crudas fechadas en bronze (el archivo histórico ya no cambia). 2026/27 pasa a ESPN, sin xG. Si vuelve Understat o se contrata API-Football, se recupera |
| Transfermarkt datasets no se reactiva | Sin valores ni plantillas de 2026/27 | Valores y posiciones de 2025/26. Plantillas actuales desde ESPN |
| Errores de cruce más frecuentes (hay 6 sistemas de ids) | Jugadores mezclados | Empezar con Understat ↔ Transfermarkt para 2025/26, que es lo que más importa |
| Errores al cruzar jugadores entre fuentes | Estadísticas mezcladas | Puntuación de confianza, tabla de revisión manual, tests dbt de unicidad |
| Querer abarcar demasiado | El proyecto se abandona | MVP primero, fases cerradas, publicar pronto |
| Supabase gratuito se pausa tras una semana sin uso | Juegos caídos | Aceptable para uso entre amigos. Reactivar o hacer un ping semanal desde Actions |
| Licencias de datos | Problemas legales | Uso no comercial, atribución visible (StatsBomb exige logo y mención), no redistribuir datos crudos |

## 13. Decisiones tomadas

- **Datos:** híbrido. Temporada actual con datos agregados para la web, más el laboratorio de eventos StatsBomb.
- **Herramientas:** stack moderno (Python, SQL, dbt, DuckDB, Next.js). No se usan Pentaho, Mondrian ni RapidMiner, aunque sí sus conceptos y las licencias o herramientas que sirvan (Tableau, Docker, Figma…).
- **Dedicación:** proyecto personal, 5-8 h/semana. No es el TFG.
- **Funcionalidades prioritarias:** buscador y comparador, jugadores similares, roles automáticos y juegos con amigos.
- **Ligas:** las 5 grandes en el MVP. Portugal, Países Bajos, Bélgica, LaLiga Hypermotion y Championship quedan registradas como nivel 2 y se activan en la fase 6, o antes si se contrata API-Football Pro (decidido el 2 de diciembre de 2026, ver sección 3).
- **Coste de datos:** solo fuentes gratuitas por ahora. Se pagará API-Football Pro (19 $/mes) solo si en la fase 3 se demuestra que las métricas defensivas suponen un gran salto de calidad (2 de diciembre de 2026). La comprobación es objetiva: comparar la estabilidad de roles y la autorrecuperación con y sin métricas defensivas, usando 2022/23 a 2024/25, que son gratis.
- **Metodología:** todo definido matemáticamente y validado con pruebas objetivas sobre los datos. El criterio de los amigos no entra en el modelo ([docs/metodologia.md](metodologia.md)).
- **Temporada de referencia:** 2025/26 para roles, similitud y percentiles, y 2026/27 como temporada en curso (tras la fase 0).
- **Por defecto, salvo cambio:** web pública gratuita, sin cuentas de usuario hasta la fase 4.

## 14. Qué podrás poner en el CV

- Pipeline de datos de extremo a extremo (ingesta incremental con límites de peticiones, lago bronze/silver/gold, dbt + DuckDB, SCD2, tests de calidad, automatización semanal con GitHub Actions).
- Integración de 5-6 fuentes heterogéneas con resolución de entidades, y adaptación del plan cuando dos fuentes dejaron de funcionar.
- Procesamiento de millones de eventos con Polars/DuckDB y benchmark de rendimiento.
- Modelos de ML: clustering de roles validado con expertos, similitud y modelo xG calibrado (AUC/Brier).
- Web interactiva en TypeScript/React con visualizaciones propias, desplegada y con usuarios reales.

## Fuentes consultadas

- [Sports Reference retira los datos avanzados de FBref (Awful Announcing)](https://awfulannouncing.com/soccer/sports-reference-pulls-advanced-data-agreement-violation-dispute.html)
- [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) y [aviso de pausa de actualizaciones (#383)](https://github.com/dcaribou/transfermarkt-datasets/discussions/383)
- [xGTables.io: descargas de datos](https://www.xgtables.io/data/) y [fuentes](https://www.xgtables.io/sources/)
- [StatsBomb Open Data](https://github.com/statsbomb/open-data) y [publicación de 5 ligas femeninas (Hudl, mayo de 2026)](https://www.hudl.com/blog/statsbomb-free-womens-data-wsl-ligaf-bundesliga-seriea-nwsl)
- [Precios de API-Football](https://www.api-football.com/pricing)
- [scoutingstats.ai: metodología de valoraciones](https://scoutingstats.ai/methodology/player-ratings) y [de roles](https://scoutingstats.ai/methodology/player-roles)
