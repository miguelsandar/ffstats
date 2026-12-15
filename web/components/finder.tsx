"use client";

import Link from "next/link";
import { useState } from "react";
import { formatInt, formatMetric, formatValue } from "@/lib/format";
import {
  appliesTo,
  filterPlayers,
  formatConditions,
  isPosition,
  parseConditions,
  playerPath,
  POSITION_NAME,
  POSITION_ORDER,
  sortPlayers,
  type Condition,
} from "@/lib/players";
import type { Meta, Player, Position } from "@/lib/types";
import { usePlayers } from "@/lib/use-players";
import { useQuery } from "@/lib/use-query";
import { Chapa } from "./chapa";
import { MetricSelect } from "./metric-select";

type FinderMeta = Pick<Meta, "clubs" | "leagues" | "metrics" | "positions">;

const PAGE = 50;
const MAX_COMPARED = 4;
const COLUMNS = ["npxg", "xa", "key_passes", "npxg_xa", "xg_buildup"];
const KEEPER_COLUMNS = ["save_pct", "goals_prevented", "xg_buildup"];

const toNumber = (text: string | null) => {
  const value = Number(text);
  return text && Number.isFinite(value) && value >= 0 ? value : null;
};

export function Finder({ season, metrics, meta }: {
  season: number;
  metrics: string[];
  meta: FinderMeta;
}) {
  const [query, setQuery] = useQuery();
  const { data, failed } = usePlayers(season);
  const [shown, setShown] = useState(PAGE);
  const [picked, setPicked] = useState<string[]>([]);

  const posParam = query.get("puesto");
  const pos: Position | null = isPosition(posParam) ? posParam : null;
  const options = metrics.filter((m) =>
    pos ? appliesTo(meta.metrics[m]!, pos) : meta.metrics[m]!.scope !== "POR",
  );
  const basics = pos === "POR" ? KEEPER_COLUMNS : COLUMNS;
  const conditions = parseConditions(query.get("percentil"), options);
  const orderParam = query.get("orden");
  const order =
    orderParam && (options.includes(orderParam) || ["age", "minutes", "value"].includes(orderParam))
      ? orderParam
      : pos === "POR" ? "save_pct" : "npxg_xa";
  const reversed = query.get("sentido") === "peor";
  const columns = [
    ...new Set([
      ...(options.includes(order) ? [order] : []),
      ...conditions.map((c) => c.metric),
      ...basics,
    ]),
  ].slice(0, 6);

  const text = query.get("nombre") ?? "";
  const league = query.get("liga");
  const maxAge = toNumber(query.get("edad"));
  const minMinutes = toNumber(query.get("minutos")) ?? 450;
  const maxMillions = toNumber(query.get("valor"));

  let results: Player[] | null = null;
  if (data) {
    const found = filterPlayers(data.players, data.metrics, {
      text,
      pos,
      league,
      maxAge,
      minMinutes,
      maxValue: maxMillions === null ? null : maxMillions * 1e6,
      conditions,
    });
    const lowerIsBetter = order === "age" || (meta.metrics[order]?.lower_is_better ?? false);
    results = sortPlayers(found, data.metrics, order, lowerIsBetter, reversed);
  }

  function filter(changes: Record<string, string | null>) {
    setShown(PAGE);
    setQuery(changes);
  }
  const setConditions = (next: Condition[]) => filter({ percentil: formatConditions(next) });
  const sortBy = (key: string) =>
    filter({ orden: key, sentido: key === order && !reversed ? "peor" : null });

  const header = (key: string, label: string, title?: string) => (
    <th
      key={key}
      scope="col"
      aria-sort={key === order ? (reversed ? "ascending" : "descending") : undefined}
      className="px-2 pb-2 text-right align-bottom font-medium"
    >
      <button
        type="button"
        title={title}
        onClick={() => sortBy(key)}
        className={`rounded-sm text-right leading-tight hover:text-ink ${key === order ? "font-bold text-ink" : ""}`}
      >
        {label}
        {key === order && <span aria-hidden="true"> {reversed ? "↑" : "↓"}</span>}
      </button>
    </th>
  );

  return (
    <>
      <form className="grid gap-5" onSubmit={(e) => e.preventDefault()}>
        <div className="flex flex-wrap items-end gap-x-4 gap-y-4">
          <label className="block w-full sm:w-56">
            <span className="mb-1 block text-sm text-ink-2">Nombre</span>
            <input
              className="control w-full"
              value={text}
              autoComplete="off"
              spellCheck={false}
              onChange={(e) => filter({ nombre: e.target.value })}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-ink-2">Puesto</span>
            <select
              className="control"
              value={pos ?? ""}
              onChange={(e) => filter({ puesto: e.target.value, orden: null, sentido: null, percentil: null })}
            >
              <option value="">Todos</option>
              {POSITION_ORDER.map((p) => (
                <option key={p} value={p}>{meta.positions[p]}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-ink-2">Liga</span>
            <select className="control" value={league ?? ""} onChange={(e) => filter({ liga: e.target.value })}>
              <option value="">Las cinco</option>
              {meta.leagues.map((l) => (
                <option key={l.key} value={l.key}>{l.name}</option>
              ))}
            </select>
          </label>
          {([
            ["edad", "Edad máxima", maxAge, ""],
            ["valor", "Valor máximo (M€)", maxMillions, ""],
            ["minutos", "Minutos mínimos", toNumber(query.get("minutos")), "450"],
          ] as const).map(([key, label, value, placeholder]) => (
            <label key={key} className="block">
              <span className="mb-1 block text-sm text-ink-2">{label}</span>
              <input
                className="control w-32"
                type="number"
                inputMode="numeric"
                min={0}
                placeholder={placeholder}
                value={value ?? ""}
                onChange={(e) => filter({ [key]: e.target.value })}
              />
            </label>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {conditions.map((c, i) => (
            <div key={i} className="flex flex-wrap items-center gap-2 rounded-md bg-data-soft px-2 py-1.5">
              <MetricSelect
                label={`Estadística de la condición ${i + 1}`}
                hideLabel
                value={c.metric}
                options={options}
                metrics={meta.metrics}
                onChange={(metric) => setConditions(conditions.map((o, j) => (j === i ? { ...o, metric } : o)))}
              />
              <label className="flex items-center gap-2">
                mejor que el
                <select
                  className="control"
                  value={c.min}
                  onChange={(e) =>
                    setConditions(conditions.map((o, j) => (j === i ? { ...o, min: Number(e.target.value) } : o)))
                  }
                >
                  {[...new Set([50, 60, 70, 80, 90, 95, c.min])].sort((a, b) => a - b).map((v) => (
                    <option key={v} value={v}>{v} %</option>
                  ))}
                </select>
              </label>
              <span>de su puesto</span>
              <button
                type="button"
                onClick={() => setConditions(conditions.filter((_, j) => j !== i))}
                className="h-11 rounded-md px-3 font-medium hover:bg-panel"
              >
                Quitar
              </button>
            </div>
          ))}
          {conditions.length < 4 && (
            <button
              type="button"
              className="control font-medium"
              onClick={() => {
                const unused = [order, ...basics].find(
                  (m) => options.includes(m) && !conditions.some((c) => c.metric === m),
                );
                setConditions([...conditions, { metric: unused ?? options[0]!, min: 80 }]);
              }}
            >
              Añadir condición
            </button>
          )}
        </div>
      </form>

      <p className="mt-8 mb-3 text-ink-2" role="status">
        {failed
          ? "No se han podido cargar los datos: el balón se ha ido a la grada. Recarga la página y sacamos de nuevo."
          : !results
            ? "Cargando jugadores…"
            : results.length === 0
              ? "Nadie cumple todo eso. Prueba a quitar una condición o a subir la edad o el valor."
              : results.length === 1
                ? "1 jugador"
                : `${formatInt(results.length)} jugadores`}
      </p>

      {results && results.length > 0 && (
        <div className="-mx-4 overflow-x-auto sm:mx-0">
          <table className="nums w-full min-w-[56rem] border-separate border-spacing-0">
            <thead className="narrow text-ink-2">
              <tr className="[&>th]:border-b-2 [&>th]:border-ink">
                <th className="w-10 pb-2"><span className="sr-only">Comparar</span></th>
                <th scope="col" className="sticky left-0 z-10 bg-page px-2 pb-2 text-left align-bottom font-medium">
                  Jugador
                </th>
                {columns.map((m) => header(m, meta.metrics[m]!.label, meta.metrics[m]!.description))}
                {header("age", "Edad")}
                {header("minutes", "Minutos")}
                {header("value", "Valor")}
              </tr>
            </thead>
            <tbody>
              {results.slice(0, shown).map((p) => {
                const checked = picked.includes(p.id);
                return (
                  <tr key={p.id} className="group/row hover:bg-panel [&>td]:border-b [&>td]:border-line">
                    <td className="pl-2">
                      <input
                        type="checkbox"
                        className="size-5 cursor-pointer accent-data"
                        aria-label={`Comparar a ${p.name}`}
                        checked={checked}
                        disabled={!checked && picked.length >= MAX_COMPARED}
                        onChange={() =>
                          setPicked(checked ? picked.filter((id) => id !== p.id) : [...picked, p.id])
                        }
                      />
                    </td>
                    <td className="sticky left-0 bg-page p-0 group-hover/row:bg-panel">
                      <Link href={playerPath(p)} prefetch={false} className="group flex w-56 items-center gap-3 px-2 py-2 sm:w-64">
                        <Chapa club={meta.clubs[p.club]!} size={34} />
                        <span className="min-w-0">
                          <span className="block truncate font-semibold decoration-data decoration-2 underline-offset-2 group-hover:underline">
                            {p.name}
                          </span>
                          <span className="narrow block truncate text-sm text-ink-2">
                            {meta.clubs[p.club]!.name}
                            {p.pos && `, ${POSITION_NAME[p.pos].toLowerCase()}`}
                          </span>
                        </span>
                      </Link>
                    </td>
                    {columns.map((m) => {
                      const i = data!.metrics.indexOf(m);
                      const pct = p.pct[i] ?? null;
                      return (
                        <td key={m} className="py-1 pl-2">
                          <span
                            className="flex items-baseline justify-end gap-2 rounded-sm px-2 py-1.5"
                            style={pct === null ? undefined : {
                              backgroundColor: `color-mix(in oklab, var(--data) ${Math.round(pct * 0.42)}%, transparent)`,
                            }}
                          >
                            {formatMetric(p.adj[i] ?? null, meta.metrics[m]!)}
                            <span className="narrow w-6 text-right text-sm opacity-75">{pct ?? ""}</span>
                          </span>
                        </td>
                      );
                    })}
                    <td className="px-2 text-right">{p.age ?? "–"}</td>
                    <td className="px-2 text-right">{formatInt(p.minutes)}</td>
                    <td className="px-2 text-right whitespace-nowrap">{formatValue(p.value)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {results && results.length > shown && (
        <button type="button" className="control mt-5 font-medium" onClick={() => setShown(shown + PAGE)}>
          Ver {Math.min(PAGE, results.length - shown)} más
        </button>
      )}
      {results && results.length > 0 && (
        <p className="mt-6 max-w-[75ch] text-sm text-ink-2">
          El número grande es la cifra por 90 minutos corregida según lo jugado. El pequeño es el
          percentil en su puesto: 90 significa mejor que el 90 % de los que juegan ahí.
        </p>
      )}

      {picked.length > 0 && (
        <div className="sticky bottom-4 z-20 mt-6 flex flex-wrap items-center gap-3 rounded-lg bg-felt-deep px-4 py-3 text-chalk shadow-lg">
          <p>
            {picked.length === 1 ? "1 jugador elegido" : `${picked.length} jugadores elegidos`}
            {picked.length === MAX_COMPARED && " (el máximo)"}
          </p>
          <Link
            href={`/comparador/?j=${picked.join(",")}`}
            className="ml-auto flex h-11 items-center rounded-md bg-pop px-4 font-semibold text-pop-ink hover:brightness-105"
          >
            Comparar
          </Link>
          <button type="button" className="h-11 rounded-md px-3 font-medium hover:bg-felt" onClick={() => setPicked([])}>
            Vaciar
          </button>
        </div>
      )}
    </>
  );
}
