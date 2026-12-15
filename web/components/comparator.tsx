"use client";

import Link from "next/link";
import type { CSSProperties } from "react";
import { initials } from "@/lib/chapa";
import { formatInt, formatMetric, formatValue } from "@/lib/format";
import { appliesTo, dodge, LOW_RELIABILITY, playerPath, POSITION_NAME, shortName } from "@/lib/players";
import type { Meta, Player } from "@/lib/types";
import { usePlayers } from "@/lib/use-players";
import { useQuery } from "@/lib/use-query";
import { useWidth } from "@/lib/use-width";
import { Chapa } from "./chapa";
import { MetricLabel } from "./metric-label";
import { PlayerSearch } from "./player-search";

const MAX = 4;
const CHAPA = 36;

export interface Suggestion {
  title: string;
  players: { id: string; name: string; club: string }[];
}

export function Comparator({ season, metrics, meta, suggestions }: {
  season: number;
  metrics: string[];
  meta: Pick<Meta, "clubs" | "leagues" | "metrics">;
  suggestions: Suggestion[];
}) {
  const [query, setQuery] = useQuery();
  const { data, failed } = usePlayers(season);
  const ids = [...new Set((query.get("j") ?? "").split(",").filter(Boolean))].slice(0, MAX);
  const chosen = ids.flatMap((id) => data?.players.find((p) => p.id === id) ?? []);
  const setIds = (next: string[]) => setQuery({ j: next.join(",") });
  const marks = distinctInitials(chosen);

  const rows = metrics
    .map((key, i) => ({ key, i, metric: meta.metrics[key]! }))
    .filter(({ metric, i }) => chosen.some((p) => appliesTo(metric, p.pos) && p.raw[i] !== null));
  const categories = [...new Set(rows.map((r) => r.metric.category))];
  const positions = [...new Set(chosen.map((p) => p.pos))];
  const unranked = chosen.filter((p) => p.pct.every((x) => x === null));
  const columns = { gridTemplateColumns: `repeat(${chosen.length}, minmax(4.25rem, 1fr))` };
  // Dos chapas van en la misma tira solo si no se pisan con el ancho que tiene la tira
  const [lane, laneWidth] = useWidth();
  const gap = laneWidth > 0 ? ((CHAPA + 2) / laneWidth) * 100 : 10;

  return (
    <>
      <div className="felt rounded-lg p-4 sm:p-6">
        <ul className="grid gap-x-6 gap-y-5 sm:grid-cols-2 lg:grid-cols-4">
          {chosen.map((p, n) => (
            <li key={p.id} className="flex items-start gap-3">
              <Chapa club={meta.clubs[p.club]!} text={marks[n]} size={64} />
              <div className="min-w-0">
                <Link href={playerPath(p)} className="leading-tight font-bold underline-offset-4 hover:underline">
                  {p.name}
                </Link>
                <p className="narrow mt-0.5 text-sm text-chalk-2">
                  {meta.clubs[p.club]!.name}
                  {p.pos && `, ${POSITION_NAME[p.pos].toLowerCase()}`}
                </p>
                <button
                  type="button"
                  onClick={() => setIds(ids.filter((id) => id !== p.id))}
                  className="-ml-2 h-9 rounded-sm px-2 text-sm font-medium hover:bg-felt-deep"
                >
                  Quitar<span className="sr-only"> a {p.name}</span>
                </button>
              </div>
            </li>
          ))}
          {ids.length < MAX && (
            <li className={chosen.length === 0 ? "sm:col-span-2" : ""}>
              <PlayerSearch
                season={season}
                label={chosen.length === 0 ? "Busca al primer jugador" : "Añadir otro jugador"}
                onPick={(p) => !ids.includes(p.id) && setIds([...ids, p.id])}
              />
            </li>
          )}
        </ul>
      </div>

      {failed && <p className="mt-6">No se han podido cargar los datos: el balón se ha ido a la grada. Recarga la página y sacamos de nuevo.</p>}
      {data && chosen.length < ids.length && (
        <p className="mt-6 text-ink-2">Alguien del enlace no jugó esta temporada en las cinco ligas y se ha quedado fuera de la convocatoria.</p>
      )}

      {ids.length === 0 && (
        <div className="mt-10">
          <h2 className="text-xl font-bold">O empieza por estos</h2>
          <ul className="mt-4 grid gap-x-10 md:grid-cols-3">
            {suggestions.map((s) => (
              <li key={s.title} className="border-b border-line py-4 md:border-0">
                <button
                  type="button"
                  onClick={() => setIds(s.players.map((p) => p.id))}
                  className="group flex w-full items-center gap-4 rounded-md text-left"
                >
                  <span className="flex shrink-0 -space-x-3">
                    {s.players.map((p) => <Chapa key={p.id} club={meta.clubs[p.club]!} size={44} />)}
                  </span>
                  <span>
                    <span className="block font-semibold decoration-data decoration-2 underline-offset-4 group-hover:underline">
                      {s.title}
                    </span>
                    <span className="block text-sm text-ink-2">{s.players.map((p) => p.name).join(", ")}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {chosen.length > 0 && (
        <>
          <div className="mt-8 max-w-[75ch] space-y-2 text-ink-2">
            <p>
              Cada tira va de 0 a 100: a qué porcentaje de los jugadores de su puesto supera cada uno
              en las cinco ligas.
            </p>
            {positions.length > 1 && (
              <p className="rounded-md bg-data-soft px-4 py-3 text-ink">
                Ojo: juegan en puestos distintos y cada uno se mide con los suyos. Un 80 de central y
                un 80 de delantero no son la misma cifra.
              </p>
            )}
            {unranked.length > 0 && (
              <p className="rounded-md bg-data-soft px-4 py-3 text-ink">
                Sin percentil por jugar menos de 450 minutos: {unranked.map((p) => p.name).join(", ")}.
              </p>
            )}
          </div>

          <div className="mt-6">
            <div className="sticky top-0 z-10 grid gap-x-8 border-b-2 border-ink bg-page py-2 md:grid-cols-[13rem_1fr_minmax(0,24rem)]">
              <span className="hidden md:block" />
              <span className="nums hidden justify-between self-end px-[18px] text-sm text-ink-2 md:flex" aria-hidden="true">
                <span>0</span><span>50</span><span>100</span>
              </span>
              <div className="grid gap-2" style={columns}>
                {chosen.map((p, n) => (
                  <span key={p.id} className="flex min-w-0 flex-col items-end pr-3">
                    <Chapa club={meta.clubs[p.club]!} text={marks[n]} size={CHAPA} />
                    <span className="narrow mt-0.5 max-w-full truncate text-sm font-semibold" title={p.name}>
                      {shortName(p.name)}
                    </span>
                  </span>
                ))}
              </div>
            </div>

            <CompareRow label="Minutos" columns={columns} values={chosen.map((p) => formatInt(p.minutes))} />
            <CompareRow label="Edad" columns={columns} values={chosen.map((p) => (p.age === null ? "–" : String(p.age)))} />
            <CompareRow label="Valor" columns={columns} values={chosen.map((p) => formatValue(p.value))} />

            {categories.map((category) => (
              <section key={category} className="border-t border-line py-5">
                <h2 className="mb-2 text-lg font-bold">{category}</h2>
                {rows.filter((r) => r.metric.category === category).map(({ key, i, metric }) => {
                  const pcts = chosen.map((p) => p.pct[i] ?? null);
                  const lanes = dodge(pcts, gap);
                  const laneCount = Math.max(...lanes) + 1;
                  const best = Math.max(...pcts.map((x) => x ?? -1));
                  const noisy = chosen.every((p) => (p.rel[i] ?? 0) < LOW_RELIABILITY);
                  return (
                    <div key={key} className="grid items-center gap-x-8 gap-y-1 py-2 md:grid-cols-[13rem_1fr_minmax(0,24rem)] md:py-1">
                      <MetricLabel metric={metric} note={noisy && <p className="narrow text-sm text-ink-2">poco fiable</p>} />
                      <div
                        ref={key === rows[0]!.key ? lane : undefined}
                        className={`relative mx-[18px] ${noisy ? "opacity-55" : ""}`}
                        style={{ height: laneCount * (CHAPA - 4) + 8 }}
                        aria-hidden="true"
                      >
                        {Array.from({ length: laneCount }, (_, lane) => (
                          <div key={lane} className="absolute inset-x-0 h-1.5 rounded-r bg-data-soft" style={{ top: lane * (CHAPA - 4) + CHAPA / 2 - 1 }} />
                        ))}
                        <div className="absolute inset-y-1 left-1/2 w-0.5 -translate-x-1/2 bg-line" />
                        {chosen.map((p, n) => pcts[n] !== null && (
                          <div
                            key={p.id}
                            className="slide-x absolute -translate-x-1/2"
                            style={{ left: `${pcts[n]}%`, top: lanes[n]! * (CHAPA - 4) + 2 }}
                          >
                            <Chapa club={meta.clubs[p.club]!} text={marks[n]} size={CHAPA} />
                          </div>
                        ))}
                      </div>
                      <dl className="nums grid gap-2" style={columns}>
                        {chosen.map((p, n) => (
                          <div key={p.id} className="text-right">
                            <dt className="sr-only">{p.name}</dt>
                            <dd className={pcts[n] !== null && pcts[n] === best && chosen.length > 1 ? "font-bold" : ""}>
                              {formatMetric(p.raw[i] ?? null, metric)}
                              <span className="narrow ml-2 inline-block w-5 text-sm font-normal text-ink-2">{pcts[n] ?? ""}</span>
                            </dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  );
                })}
              </section>
            ))}
            <p className="mt-4 max-w-[75ch] text-sm text-ink-2">
              A la derecha, la cifra por 90 minutos y, en pequeño, el percentil. En negrita, el
              percentil más alto.
            </p>
          </div>
        </>
      )}
    </>
  );
}

function CompareRow({ label, values, columns }: {
  label: string;
  values: string[];
  columns: CSSProperties;
}) {
  return (
    <div className="grid items-center gap-x-8 py-1.5 md:grid-cols-[13rem_1fr_minmax(0,24rem)]">
      <p className="font-medium">{label}</p>
      <span className="hidden md:block" />
      <div className="nums grid gap-2" style={columns}>
        {values.map((value, i) => (
          <p key={i} className="pr-7 text-right whitespace-nowrap">{value}</p>
        ))}
      </div>
    </div>
  );
}

/** Iniciales de cada chapa. Si dos coinciden, se usan las tres primeras letras del apellido. */
function distinctInitials(players: Player[]): string[] {
  const marks = players.map((p) => initials(p.name));
  return marks.map((mark, i) =>
    marks.indexOf(mark) === marks.lastIndexOf(mark)
      ? mark
      : (players[i]!.name.split(" ").at(-1) ?? mark).slice(0, 3).toUpperCase(),
  );
}
