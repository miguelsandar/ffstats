"use client";

import { useState } from "react";
import { formatInt, formatMetric, seasonLabel } from "@/lib/format";
import { appliesTo, LOW_RELIABILITY, POSITION_NAME } from "@/lib/players";
import type { Club, Metric, SeasonRecord } from "@/lib/types";
import { Chapa } from "./chapa";
import { MetricLabel } from "./metric-label";

const GRID =
  "grid grid-cols-[1fr_auto] items-center gap-x-6 gap-y-1 md:grid-cols-[15rem_1fr_4.5rem_4.5rem_4.5rem]";

/** Rendimiento de un jugador en una temporada: una tira de 0 a 100 por estadística. */
export function SeasonPanel({ seasons, metricKeys, metrics, clubs, leagues }: {
  seasons: SeasonRecord[]; // de la más reciente a la más antigua
  metricKeys: string[];
  metrics: Record<string, Metric>;
  clubs: Record<string, Club>;
  leagues: Record<string, string>;
}) {
  const [chosen, setChosen] = useState(0);
  const [inLeague, setInLeague] = useState(false);
  const season = seasons[chosen]!;
  const percentiles = inLeague ? season.pct_league : season.pct;
  const rows = metricKeys
    .map((key, i) => ({ key, i, metric: metrics[key]! }))
    .filter((r) => appliesTo(r.metric, season.pos) && season.raw[r.i] !== null);
  const categories = [...new Set(rows.map((r) => r.metric.category))];
  const ranked = rows.some((r) => percentiles[r.i] !== null);

  return (
    <section aria-labelledby="rendimiento">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <h2 id="rendimiento" className="wide text-3xl">Rendimiento</h2>
        <div className="flex flex-wrap gap-4">
          <label className="block">
            <span className="mb-1 block text-sm text-ink-2">Temporada</span>
            <select className="control" value={chosen} onChange={(e) => setChosen(Number(e.target.value))}>
              {seasons.map((s, i) => (
                <option key={s.season} value={i}>{seasonLabel(s.season)}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-ink-2">Comparado con</span>
            <select className="control" value={inLeague ? "liga" : "todas"} onChange={(e) => setInLeague(e.target.value === "liga")}>
              <option value="todas">Las cinco ligas</option>
              <option value="liga">Su liga, {leagues[season.league]}</option>
            </select>
          </label>
        </div>
      </div>

      <p className="mt-5 max-w-[70ch]">
        {season.clubs.map((c) => clubs[c]!.name).join(" y ")}, {season.age !== null && `${season.age} años. `}
        {formatInt(season.matches)} {season.matches === 1 ? "partido" : "partidos"} y{" "}
        {formatInt(season.minutes)} minutos, con {formatInt(season.goals)}{" "}
        {season.goals === 1 ? "gol" : "goles"} y {formatInt(season.assists)}{" "}
        {season.assists === 1 ? "asistencia" : "asistencias"}.{" "}
        {season.pos && ranked && (
          <span className="text-ink-2">
            Cada chapa dice a qué porcentaje de los de su puesto ({POSITION_NAME[season.pos].toLowerCase()}) supera.
          </span>
        )}
      </p>
      {rows.length === 0 && (
        <p className="mt-3 text-ink-2">Jugó muy poco y la fuente no da su puesto, así que no hay estadísticas.</p>
      )}
      {rows.length > 0 && !ranked && (
        <p className="mt-3 max-w-[70ch] rounded-md bg-data-soft px-4 py-3">
          Con menos de 450 minutos no se calcula el percentil: sería más suerte que rendimiento.
        </p>
      )}

      {rows.length > 0 && (
        <div className={`${GRID} mt-8 hidden border-b-2 border-ink pb-2 text-sm text-ink-2 md:grid`} aria-hidden="true">
          <span />
          <span className={`nums flex justify-between ${ranked ? "" : "invisible"}`}>
            <span>0</span><span>50</span><span>100</span>
          </span>
          <span className="narrow text-right">Por 90 min</span>
          <span className="narrow text-right">Corregida</span>
          <span className="narrow text-right">Fiabilidad</span>
        </div>
      )}
      {categories.map((category) => (
        <div key={category} className="border-b border-line py-5">
          <h3 className="mb-2 text-lg font-bold">{category}</h3>
          <ul className="space-y-4 md:space-y-1">
            {rows.filter((r) => r.metric.category === category).map(({ key, i, metric }) => {
              const pct = percentiles[i] ?? null;
              const rel = season.rel[i] ?? 0;
              const noisy = rel < LOW_RELIABILITY;
              return (
                <li key={key} className={GRID}>
                  <MetricLabel metric={metric} note={noisy && <p className="narrow text-sm text-ink-2">poco fiable</p>} />
                  <div className={`order-last col-span-2 md:order-none md:col-span-1 ${noisy ? "opacity-55" : ""}`}>
                    {pct !== null && (
                      <div className="relative mx-4 h-10" role="img" aria-label={`Percentil ${pct}`}>
                        <div className="absolute inset-x-0 top-1/2 h-2.5 -translate-y-1/2 rounded-r bg-data-soft" />
                        <div className="slide-x absolute top-1/2 left-0 h-2.5 -translate-y-1/2 bg-data" style={{ width: `${pct}%` }} />
                        <div className="absolute top-1/2 left-1/2 h-4 w-0.5 -translate-1/2 bg-page" />
                        <div className="slide-x absolute top-1/2 -translate-1/2" style={{ left: `${pct}%` }}>
                          <Chapa club={clubs[season.club]!} text={String(pct)} size={40} />
                        </div>
                      </div>
                    )}
                  </div>
                  <p className="nums text-right text-lg font-semibold">{formatMetric(season.raw[i] ?? null, metric)}</p>
                  <p className="nums hidden text-right text-ink-2 md:block">{formatMetric(season.adj[i] ?? null, metric)}</p>
                  <p className="nums hidden text-right text-ink-2 md:block">{Math.round(rel * 100)} %</p>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
      <p className={`mt-4 max-w-[75ch] text-sm text-ink-2 ${rows.length ? "" : "hidden"}`}>
        La cifra corregida se acerca a la media del puesto cuando hay pocos minutos, y es la que
        ordena a los jugadores. La fiabilidad dice cuánto de esa cifra es suyo y no de la media.
      </p>
    </section>
  );
}
