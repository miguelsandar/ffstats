"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useRef, useState } from "react";
import { formatMetric } from "@/lib/format";
import {
  appliesTo,
  DEFAULT_AXES,
  isPosition,
  playerPath,
  POSITION_NAME,
  POSITION_ORDER,
  shortName,
} from "@/lib/players";
import { linear, median, nearest, niceTicks, paddedExtent, placeLabels } from "@/lib/scale";
import type { Meta, Player, PlayersFile, Position } from "@/lib/types";
import { usePlayers } from "@/lib/use-players";
import { useQuery } from "@/lib/use-query";
import { useWidth } from "@/lib/use-width";
import { ChapaArt } from "./chapa";
import { MetricSelect } from "./metric-select";

type MapMeta = Pick<Meta, "clubs" | "leagues" | "metrics" | "positions">;

interface Spot {
  x: number;
  y: number;
  label: string;
  player: Player;
  vx: number;
  vy: number;
  px: number;
  py: number;
  /** Es del equipo resaltado (o no hay ninguno resaltado). */
  lit: boolean;
}

/** Medidas del gráfico. Arriba y abajo queda sitio para elegir el eje. */
function frameFor(width: number, height: number) {
  const small = width < 640;
  return {
    small,
    radius: small ? 8 : 11,
    box: { left: small ? 44 : 58, right: width - 18, top: 76, bottom: height - 92 },
  };
}

function layOut(
  data: PlayersFile,
  metrics: Meta["metrics"],
  { pos, league, club, xKey, yKey }: { pos: Position; league: string; club: string; xKey: string; yKey: string },
  width: number,
  height: number,
) {
  const { small, radius, box } = frameFor(width, height);
  const xi = data.metrics.indexOf(xKey);
  const yi = data.metrics.indexOf(yKey);
  // La escala es la de todo el puesto, para que no salte al elegir una liga
  const all = data.players.filter((p) => p.pos === pos && p.pct[xi] !== null && p.pct[yi] !== null);
  const xs = all.map((p) => p.adj[xi]!);
  const ys = all.map((p) => p.adj[yi]!);
  // En las métricas en las que menos es mejor, el eje va al revés: arriba y derecha, siempre bien
  const domain = (values: number[], key: string): [number, number] => {
    const [min, max] = paddedExtent(values);
    return metrics[key]!.lower_is_better ? [max, min] : [min, max];
  };
  const xDomain = domain(xs, xKey);
  const yDomain = domain(ys, yKey);
  const sx = linear(...xDomain, box.left, box.right);
  const sy = linear(...yDomain, box.bottom, box.top);
  const spots: Spot[] = all
    .filter((p) => !league || p.league === league)
    .map((p) => {
      const vx = p.adj[xi]!;
      const vy = p.adj[yi]!;
      return {
        x: sx(vx),
        y: sy(vy),
        vx,
        vy,
        px: p.pct[xi]!,
        py: p.pct[yi]!,
        label: shortName(p.name),
        player: p,
        lit: !club || p.club === club,
      };
    });
  const lit = spots.filter((s) => s.lit);
  // Llevan nombre los que están más arriba y a la derecha, y los mejores de cada eje
  const merit = (s: Spot) => {
    const a = (s.x - box.left) / (box.right - box.left);
    const b = (box.bottom - s.y) / (box.bottom - box.top);
    return Math.max(a + b, 1.35 * Math.max(a, b));
  };
  const ticks = (range: [number, number], count: number, scale: (v: number) => number) =>
    niceTicks(Math.min(...range), Math.max(...range), count).map((v) => ({ v, at: scale(v) }));
  const xMedian = sx(median(xs));
  return {
    // Las del equipo resaltado, encima de las demás
    spots: club ? [...spots.filter((s) => !s.lit), ...lit] : spots,
    lit: lit.length,
    labels: placeLabels([...lit].sort((a, b) => merit(b) - merit(a)), lit, box, {
      limit: small ? 6 : club ? 12 : 14,
      radius,
      // Que ningún nombre pise la palabra «mediana»
      reserved: [{ x0: xMedian, x1: xMedian + 56, y0: box.top, y1: box.top + 18 }],
    }),
    xTicks: ticks(xDomain, small ? 4 : 8, sx),
    yTicks: ticks(yDomain, 6, sy),
    xMedian,
    yMedian: sy(median(ys)),
  };
}

/** Clubes de cada liga con jugadores en la temporada, por orden alfabético. */
function clubsByLeague(data: PlayersFile | null, meta: MapMeta, league: string) {
  const leagueOf = new Map(data?.players.map((p) => [p.club, p.league]));
  return meta.leagues
    .filter((l) => !league || l.key === league)
    .map((l) => ({
      ...l,
      clubs: [...leagueOf]
        .filter(([, key]) => key === l.key)
        .map(([id]) => ({ id, name: meta.clubs[id]!.name }))
        .sort((a, b) => a.name.localeCompare(b.name, "es")),
    }));
}

export function PlayerMap({ season, metrics, meta }: {
  season: number;
  metrics: string[];
  meta: MapMeta;
}) {
  const router = useRouter();
  const [query, setQuery] = useQuery();
  const { data, failed } = usePlayers(season);
  const [frame, width, height] = useWidth();
  const [hovered, setHovered] = useState<string | null>(null);
  const touching = useRef(false);

  const posParam = query.get("puesto");
  const pos = isPosition(posParam) ? posParam : "EXT";
  const league = query.get("liga") ?? "";
  const clubParam = query.get("equipo") ?? "";
  const club = meta.clubs[clubParam] ? clubParam : "";
  const options = metrics.filter((m) => appliesTo(meta.metrics[m]!, pos));
  const axis = (key: string, fallback: string) => {
    const value = query.get(key);
    return value && options.includes(value) ? value : fallback;
  };
  const xKey = axis("x", DEFAULT_AXES[pos][0]);
  const yKey = axis("y", DEFAULT_AXES[pos][1]);
  const xMetric = meta.metrics[xKey]!;
  const yMetric = meta.metrics[yKey]!;

  const chart = useMemo(
    () =>
      data && width > 0 && height > 0
        ? layOut(data, meta.metrics, { pos, league, club, xKey, yKey }, width, height)
        : null,
    [data, meta, pos, league, club, xKey, yKey, width, height],
  );
  const { radius, box } = frameFor(width, height);
  const groups = clubsByLeague(data, meta, league);

  const active = chart?.spots.find((s) => s.player.id === hovered) ?? null;
  const clubIds = [...new Set(chart?.spots.map((s) => s.player.club))];
  // Cuántos jugadores de cada equipo hay en el mapa del puesto: se ve antes de elegir
  const perClub = new Map<string, number>();
  for (const s of chart?.spots ?? []) perClub.set(s.player.club, (perClub.get(s.player.club) ?? 0) + 1);
  const bands = chart ? [...chart.xTicks.map((t) => t.at)].sort((a, b) => a - b) : [];

  function moveBy(step: number) {
    if (!chart?.spots.length) return;
    const ordered = chart.spots.filter((s) => s.lit).sort((a, b) => a.x - b.x);
    const now = ordered.findIndex((s) => s.player.id === hovered);
    const next = now < 0 ? ordered.length - 1 : (now + step + ordered.length) % ordered.length;
    setHovered(ordered[next]!.player.id);
  }

  const hitAt = (e: React.PointerEvent<SVGSVGElement> | React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const reachable = club ? chart!.spots.filter((s) => s.lit) : chart!.spots;
    return nearest(reachable, e.clientX - rect.left, e.clientY - rect.top, 26);
  };

  return (
    <section aria-label="Mapa de jugadores">
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
        <fieldset className="-mx-4 max-w-[100vw] min-w-0 sm:mx-0">
          <legend className="mb-1 px-4 text-sm text-chalk-2 sm:px-0">Puesto</legend>
          {/* En el móvil los puestos van en una sola fila que se desliza */}
          <div className="flex gap-1 overflow-x-auto px-4 [scrollbar-width:none] sm:flex-wrap sm:px-0">
            {POSITION_ORDER.map((p) => (
              <button
                key={p}
                type="button"
                aria-pressed={p === pos}
                onClick={() => setQuery({ puesto: p, x: null, y: null })}
                className={`h-11 shrink-0 rounded-md px-3 font-medium max-sm:px-2.5 max-sm:[font-stretch:84%] ${p === pos ? "bg-pop text-pop-ink" : "bg-felt-deep hover:bg-felt-2"}`}
              >
                {meta.positions[p]}
              </button>
            ))}
          </div>
        </fieldset>
        <div className="grid w-full grid-cols-2 gap-3 sm:flex sm:w-auto sm:gap-6">
          <label className="block min-w-0">
            <span className="mb-1 block text-sm text-chalk-2">Liga</span>
            <select
              className="control w-full border-transparent"
              value={league}
              onChange={(e) => setQuery({ liga: e.target.value, equipo: null })}
            >
              <option value="">Las cinco</option>
              {meta.leagues.map((l) => (
                <option key={l.key} value={l.key}>
                  {l.name}
                </option>
              ))}
            </select>
          </label>
          <label className="block min-w-0">
            <span className="mb-1 block text-sm text-chalk-2">Resaltar equipo</span>
            <select
              className={`control w-full border-transparent sm:w-52 ${club ? "outline-3 outline-pop" : ""}`}
              value={club}
              onChange={(e) => setQuery({ equipo: e.target.value })}
            >
              <option value="">Sin resaltar</option>
              {groups.map((g) => (
                <optgroup key={g.key} label={g.name}>
                  {g.clubs.map((c) => (
                    <option key={c.id} value={c.id}>
                      {chart ? `${c.name} · ${perClub.get(c.id) ?? 0}` : c.name}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </label>
        </div>
        {club && chart && (
          <p role="status" className="sr-only">
            {chart.lit === 0
              ? `Ningún ${POSITION_NAME[pos].toLowerCase()} del equipo con 450 minutos o más`
              : chart.lit === 1
                ? `1 ${POSITION_NAME[pos].toLowerCase()} resaltado`
                : `${chart.lit} ${meta.positions[pos].toLowerCase()} resaltados`}
          </p>
        )}
      </div>

      {/* Alto: el que deja la pantalla, para ver el mapa entero sin bajar */}
      <div
        ref={frame}
        className="relative mt-4 h-[520px] rounded-lg border-2 border-chalk/70 bg-felt sm:h-[clamp(460px,calc(100svh-20rem),680px)]"
      >
        {!chart && (
          <p className="absolute inset-0 grid place-items-center text-chalk-2">
            {failed ? "No se han podido cargar los datos: el balón se ha ido a la grada. Recarga la página y sacamos de nuevo." : "Colocando las chapas…"}
          </p>
        )}
        {chart && (
          <svg
            width={width}
            height={height}
            role="application"
            tabIndex={0}
            aria-label={`${chart.lit} jugadores según ${xMetric.label} y ${yMetric.label}. Muévete con las flechas izquierda y derecha y abre la ficha con Intro.`}
            className={`block touch-pan-y rounded-md ${active ? "cursor-pointer" : ""}`}
            onPointerDown={(e) => {
              touching.current = e.pointerType !== "mouse";
            }}
            onPointerMove={(e) => setHovered(hitAt(e)?.player.id ?? null)}
            onPointerLeave={(e) => e.pointerType === "mouse" && setHovered(null)}
            onClick={(e) => {
              const hit = hitAt(e);
              // En táctil, el primer toque enseña los datos y el segundo abre la ficha
              if (hit && (!touching.current || hit.player.id === hovered)) router.push(playerPath(hit.player));
              else setHovered(hit?.player.id ?? null);
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight") moveBy(1);
              else if (e.key === "ArrowLeft") moveBy(-1);
              else if (e.key === "Enter" && active) router.push(playerPath(active.player));
              else return;
              e.preventDefault();
            }}
          >
            <defs>
              {clubIds.map((id) => (
                <symbol key={id} id={`chapa-${id}`} viewBox="0 0 100 100">
                  <ChapaArt club={meta.clubs[id]!} />
                </symbol>
              ))}
            </defs>

            {/* Bandas de césped entre marcas: hacen de cuadrícula vertical */}
            {bands.map((x, i) =>
              i % 2 === 0 ? (
                <rect
                  key={x}
                  x={x}
                  y={box.top}
                  width={(bands[i + 1] ?? box.right) - x}
                  height={box.bottom - box.top}
                  className="fill-chalk/5"
                />
              ) : null,
            )}
            {chart.yTicks.map((t) => (
              <g key={t.v}>
                <line x1={box.left} x2={box.right} y1={t.at} y2={t.at} className="stroke-chalk/15" />
                <text x={box.left - 8} y={t.at} textAnchor="end" dominantBaseline="central" className="nums fill-chalk-2 text-xs">
                  {formatMetric(t.v, yMetric)}
                </text>
              </g>
            ))}
            {chart.xTicks.map((t) => (
              <text key={t.v} x={t.at} y={box.bottom + 18} textAnchor="middle" className="nums fill-chalk-2 text-xs">
                {formatMetric(t.v, xMetric)}
              </text>
            ))}

            {/* Las medianas resbalan con las chapas */}
            <g className="slide" style={{ transform: `translateX(${chart.xMedian}px)` }}>
              <line y1={box.top} y2={box.bottom} className="stroke-chalk/70" strokeWidth="1.5" strokeDasharray="6 4" />
              <text x={6} y={box.top + 4} dominantBaseline="hanging" className="fill-chalk text-xs">
                mediana
              </text>
            </g>
            <g className="slide" style={{ transform: `translateY(${chart.yMedian}px)` }}>
              <line x1={box.left} x2={box.right} className="stroke-chalk/70" strokeWidth="1.5" strokeDasharray="6 4" />
            </g>

            {chart.spots.map((s) => (
              <g
                key={s.player.id}
                className="slide"
                style={{ transform: `translate(${s.x}px, ${s.y}px)`, opacity: s.lit ? 1 : 0.18 }}
              >
                <circle r={radius + 1.5} className="fill-felt" />
                <use href={`#chapa-${s.player.club}`} x={-radius} y={-radius} width={radius * 2} height={radius * 2} />
              </g>
            ))}
            {/* Los nombres aparecen cuando las chapas ya han llegado. La chapa activa crece y
                taparía el suyo, que ya sale en la ficha flotante. */}
            <g key={`${pos}-${league}-${club}-${xKey}-${yKey}`} className="settle">
              {chart.labels.filter(({ spot }) => spot !== active).map(({ spot, x, y, anchor }) => (
                <text
                  key={spot.player.id}
                  x={x}
                  y={y}
                  textAnchor={anchor}
                  dominantBaseline="central"
                  className="narrow pointer-events-none fill-chalk stroke-felt text-[13px] font-semibold"
                  strokeWidth="3"
                  paintOrder="stroke"
                >
                  {spot.label}
                </text>
              ))}
            </g>
            {active && (
              <g transform={`translate(${active.x} ${active.y})`} className="pointer-events-none">
                <circle r={radius * 1.9 + 3} className="fill-pop" />
                <use
                  href={`#chapa-${active.player.club}`}
                  x={-radius * 1.9}
                  y={-radius * 1.9}
                  width={radius * 3.8}
                  height={radius * 3.8}
                />
              </g>
            )}
          </svg>
        )}
        {/* Cada eje se elige en su sitio: el vertical arriba y el horizontal abajo */}
        <div className="absolute top-3 left-3 flex items-center gap-2 text-xl">
          <span aria-hidden="true">↑</span>
          <MetricSelect label="Eje vertical" hideLabel onFelt value={yKey} options={options} metrics={meta.metrics} onChange={(y) => setQuery({ y })} />
        </div>
        <div className="absolute right-3 bottom-3 flex items-center gap-2 text-xl">
          <MetricSelect label="Eje horizontal" hideLabel onFelt value={xKey} options={options} metrics={meta.metrics} onChange={(x) => setQuery({ x })} />
          <span aria-hidden="true">→</span>
        </div>
        {active && (
          <div
            role="status"
            className="pointer-events-none absolute z-10 w-60 rounded-md bg-panel p-3 text-ink shadow-lg"
            style={{
              left: Math.min(Math.max(active.x - 120, 4), width - 244),
              ...(active.y > 200
                ? { bottom: height - active.y + radius * 1.9 + 10 }
                : { top: active.y + radius * 1.9 + 10 }),
            }}
          >
            <p className="font-bold">{active.player.name}</p>
            <p className="text-sm text-ink-2">
              {meta.clubs[active.player.club]!.name}
              {active.player.age !== null && `, ${active.player.age} años`}
            </p>
            <dl className="mt-2 grid grid-cols-[auto_1fr] items-baseline gap-x-2 gap-y-0.5 text-sm">
              {([[active.vy, active.py, yMetric], [active.vx, active.px, xMetric]] as const).map(([v, p, m], i) => (
                <div key={i} className="contents">
                  <dd className="nums text-base font-bold">{formatMetric(v, m)}</dd>
                  <dt className="text-ink-2">
                    {m.label} <span className="narrow whitespace-nowrap">· percentil {p}</span>
                  </dt>
                </div>
              ))}
            </dl>
          </div>
        )}
      </div>
      <div className="mt-4 flex flex-wrap items-start justify-between gap-x-10 gap-y-3 text-sm">
        <dl className="max-w-[70ch] space-y-1 text-chalk-2">
          {[...new Set([yKey, xKey])].map((key) => (
            <div key={key}>
              <dt className="inline font-semibold text-chalk">{meta.metrics[key]!.label}: </dt>
              <dd className="inline">{meta.metrics[key]!.description}.</dd>
            </div>
          ))}
        </dl>
        <Link
          href={`/buscador/?puesto=${pos}${league && `&liga=${league}`}&orden=${xKey}`}
          className="font-semibold text-chalk underline decoration-pop decoration-2 underline-offset-4 hover:text-pop"
        >
          Verlos en una tabla
        </Link>
      </div>
    </section>
  );
}
