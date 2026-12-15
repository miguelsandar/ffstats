# La web

Web estática hecha con Next.js, TypeScript y Tailwind, en [`web/`](../web). No consulta ninguna base de datos: lee los JSON que escribe `ffstats export` ([arquitectura](arquitectura-datos.md#de-gold-a-la-web-métricas-y-exportación)).

| Página | Qué hace |
|---|---|
| `/` | Mapa de jugadores: dos estadísticas, un puesto y, si se quiere, una liga y un equipo resaltado |
| `/buscador/` | Tabla con filtros por puesto, liga, edad, valor, minutos y percentil mínimo en hasta cuatro estadísticas |
| `/jugador/<nombre>-<id>/` | Ficha: en qué destaca y en qué flojea, percentiles de cada temporada, valor de mercado y trayectoria |
| `/comparador/` | Hasta cuatro jugadores en las mismas tiras |
| `/metodo/` | Cómo se calculan las cifras, para quien no sabe de estadística |

Los filtros se guardan en la dirección, así que cualquier búsqueda o comparación se puede compartir con un enlace.

## Diseño: las chapas

No se pueden usar fotos de jugadores ni escudos de clubes sin licencia, y una web de estadísticas sin caras queda fría. La solución es el juego de las chapas: **cada jugador es una chapa pintada con la camiseta de su equipo**, y los gráficos son el tapete verde donde se juega.

- **Chapas.** Se dibujan en SVG con 21 dientes, como las de verdad. Las camisetas de los clubes están en [`config/clubs.toml`](../config/clubs.toml): un patrón (rayas, mitades, banda cruzada…) y dos o tres colores. Un club nuevo sin camiseta sale en gris y la exportación avisa.
- **Función, no adorno.** En la ficha, el número de la chapa es el percentil. En el comparador, la chapa lleva las iniciales. Al cambiar los ejes del mapa, las chapas resbalan hasta su sitio y los nombres aparecen cuando han llegado.
- **Color.** El color fuerte lo ponen las camisetas. El resto son tres: verde tapete, tiza y un amarillo para lo que se puede pulsar. Hay versión clara y oscura, según el sistema.
- **Letra.** Una sola familia, Archivo, en tres anchuras: ancha en los títulos, normal en el texto y estrecha en las tablas.
- **El color nunca es el único dato.** Dos jugadores del mismo equipo se distinguen por las iniciales, y todo lo que enseña un gráfico está también escrito.
- **Primera pantalla.** El mapa ocupa el alto que deja la pantalla, para verlo entero sin bajar. En el móvil, los puestos van en una fila que se desliza y las chapas asoman ya en la primera pantalla.
- **Cada estadística se explica donde sale.** El «?» junto a su nombre despliega qué mide. Funciona también en el móvil, donde no hay ratón para un `title`.

## Decisiones

- **Las cifras que ordenan son las corregidas** ([metodología](metodologia.md#2-contracción-bayesiana-empírica-pocos-minutos)). La ficha enseña también la cifra sin corregir y la fiabilidad. Por debajo del 25 % sale atenuada, como "poco fiable".
- **De momento, solo 2025/26 y anteriores.** La 2026/27 viene de ESPN, con otras estadísticas, y se añadirá aparte.
- **Gráficos propios en SVG**, sin librería: hacen falta chapas en los ejes y en las tiras, y así se descarga menos.
- **Una página por jugador** (2.691), construida de antemano. Cada una pesa unos 100 KB más dos ficheros de unos 40 KB que Next usa para navegar sin recargar. En total son unos 10.800 ficheros y 415 MB (unos 65 MB comprimidos), y la construcción tarda menos de 10 segundos. GitHub Pages admite hasta 1 GB por web. Si las temporadas nuevas lo acercan al límite, la primera mejora es dibujar cada camiseta una sola vez por página y repetirla con `<use>`.
- **Resumen de la ficha.** «Destaca en» y «Flojea en» enseñan hasta tres estadísticas con percentil de 70 o más, o de 30 o menos, y solo si la cifra es fiable. Las de «menos es mejor», como las amarillas, no entran: no dicen cómo juega.
- **Vista previa al compartir.** Todas las páginas llevan título, descripción y una imagen del mapa ([`web/public/og.png`](../web/public/og.png)) para WhatsApp, LinkedIn o X.

## Uso

Requisitos: Node 24 o posterior y los datos exportados (`uv run ffstats export`).

```bash
cd web
npm install
npm run dev         # http://localhost:3000
npm run build       # web lista para publicar en web/out/
npm run lint && npm run typecheck && npm test
```

Después de volver a exportar hay que reiniciar `npm run dev`, que es quien copia los datos a la web.

## Publicación

La web está en [miguelsandar.github.io/ffstats](https://miguelsandar.github.io/ffstats/). GitHub Pages la sirve desde la rama `gh-pages`, que solo tiene la web ya construida: los datos no están en el repositorio y GitHub Actions no podría construirla.

```bash
cd web
npm run deploy      # construye bajo /ffstats y sube web/out/ a gh-pages
```

[`scripts/deploy.sh`](../web/scripts/deploy.sh) construye con `BASE_PATH=/ffstats`, porque la web no cuelga de la raíz del dominio, y añade `.nojekyll` para que GitHub Pages sirva la carpeta `_next`. Cada publicación sustituye la rama por un único commit nuevo.
