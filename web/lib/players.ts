import type { Metric, MetricValues, Player, Position } from "./types";

export const POSITION_ORDER: Position[] = ["POR", "DFC", "LAT", "MC", "EXT", "DC"];

/** Singular de cada puesto, para las fichas. */
export const POSITION_NAME: Record<Position, string> = {
  POR: "Portero",
  DFC: "Central",
  LAT: "Lateral",
  MC: "Centrocampista",
  EXT: "Extremo",
  DC: "Delantero",
};

/** Las dos métricas con las que se abre el mapa de cada puesto. */
export const DEFAULT_AXES: Record<Position, [string, string]> = {
  POR: ["save_pct", "goals_prevented"],
  DFC: ["xg_buildup", "npxg"],
  LAT: ["xg_buildup", "xa"],
  MC: ["xg_buildup", "npxg_xa"],
  EXT: ["npxg", "xa"],
  DC: ["npxg", "xa"],
};

/** Por debajo de esta fiabilidad, la cifra es más media del puesto que jugador. */
export const LOW_RELIABILITY = 0.25;

export const isPosition = (x: string | null): x is Position =>
  x !== null && (POSITION_ORDER as string[]).includes(x);

export const appliesTo = (metric: Metric, pos: Position | null) =>
  metric.scope === "todos" || pos === null || (metric.scope === "POR") === (pos === "POR");

/** Nombre corto para gráficos y columnas: el apellido, o el nombre entero si es una sola palabra. */
export const shortName = (name: string) =>
  /\b(j[uú]nior|jr\.?)$/i.test(name) ? name : name.split(" ").slice(1).join(" ") || name;

/** tm-937958 → /jugador/lamine-yamal-937958/ */
export const playerPath = (p: { id: string; slug: string }) => `/jugador/${playerParam(p)}/`;
export const playerParam = (p: { id: string; slug: string }) =>
  `${p.slug}-${p.id.replace(/^tm-/, "")}`;

/** Sin acentos ni mayúsculas: "Ødegaard" se encuentra escribiendo "odegaard". */
export const normalize = (text: string) =>
  text
    .toLowerCase()
    .replace(/[øđłıßæ]/g, (c) => ({ ø: "o", đ: "d", ł: "l", ı: "i", ß: "ss", æ: "ae" })[c]!)
    .normalize("NFKD")
    .replace(/\p{M}/gu, "");

/** Coincidencias por nombre: primero las que empiezan así y, entre ellas, los que más juegan. */
export function searchPlayers(players: Player[], text: string, limit = 8): Player[] {
  const query = normalize(text.trim());
  if (!query) return [];
  const scored: { player: Player; rank: number }[] = [];
  for (const player of players) {
    const name = normalize(player.name);
    const rank = name.startsWith(query) ? 0 : name.includes(` ${query}`) ? 1 : 2;
    if (rank < 2 || name.includes(query)) scored.push({ player, rank });
  }
  return scored
    .sort((a, b) => a.rank - b.rank || b.player.minutes - a.player.minutes)
    .slice(0, limit)
    .map((s) => s.player);
}

export interface Condition {
  metric: string;
  min: number;
}

export interface Filters {
  text: string;
  pos: Position | null;
  league: string | null;
  maxAge: number | null;
  minMinutes: number;
  maxValue: number | null;
  conditions: Condition[];
}

/** Los percentiles solo existen a partir de 450 minutos, así que exigir uno ya exige ambos. */
export function filterPlayers(players: Player[], metrics: string[], f: Filters): Player[] {
  const query = normalize(f.text.trim());
  const conditions = f.conditions.map((c) => [metrics.indexOf(c.metric), c.min] as const);
  return players.filter(
    (p) =>
      (!f.pos || p.pos === f.pos) &&
      (!f.league || p.league === f.league) &&
      p.minutes >= f.minMinutes &&
      (f.maxAge === null || (p.age !== null && p.age <= f.maxAge)) &&
      (f.maxValue === null || (p.value !== null && p.value <= f.maxValue)) &&
      conditions.every(([i, min]) => (p.pct[i] ?? -1) >= min) &&
      (!query || normalize(p.name).includes(query)),
  );
}

/** Columnas que no son métricas por las que también se puede ordenar. */
export type BasicColumn = "age" | "minutes" | "value";
const isBasic = (key: string): key is BasicColumn => ["age", "minutes", "value"].includes(key);

/** De mejor a peor (o al revés). Quien no tiene el dato va siempre al final. */
export function sortPlayers(
  players: Player[],
  metrics: string[],
  key: string,
  lowerIsBetter: boolean,
  reversed: boolean,
): Player[] {
  const index = metrics.indexOf(key);
  const valueOf = (p: Player) => (isBasic(key) ? p[key] : (p.adj[index] ?? null));
  const sign = lowerIsBetter !== reversed ? 1 : -1;
  return [...players].sort((a, b) => {
    const [x, y] = [valueOf(a), valueOf(b)];
    if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1;
    return sign * (x - y) || b.minutes - a.minutes;
  });
}

/** "xa:80,npxg:70" ↔ condiciones de percentil mínimo, para guardarlas en la URL. */
export const parseConditions = (text: string | null, metrics: string[]): Condition[] =>
  (text ?? "").split(",").flatMap((part) => {
    const [metric, min] = part.split(":");
    const value = Number(min);
    return metric && metrics.includes(metric) && value >= 1 && value <= 99
      ? [{ metric, min: Math.round(value) }]
      : [];
  });
export const formatConditions = (conditions: Condition[]) =>
  conditions.map((c) => `${c.metric}:${c.min}`).join(",");

/**
 * Reparte las chapas que se pisarían en la misma tira: cada jugador va a la primera fila en la
 * que nadie esté a menos de `gap` puntos. Se colocan en el orden en que se eligieron, para que
 * no bailen de una estadística a otra.
 */
export function dodge(percentiles: (number | null)[], gap: number): number[] {
  const rows: number[][] = [];
  return percentiles.map((p) => {
    if (p === null) return 0;
    let row = rows.findIndex((taken) => taken.every((other) => Math.abs(other - p) >= gap));
    if (row < 0) row = rows.push([]) - 1;
    rows[row]!.push(p);
    return row;
  });
}

/**
 * Lo mejor y lo más flojo de una temporada: percentiles lejos de la media (70 o más, 30 o
 * menos) en cifras fiables. Las de «menos es mejor», como las amarillas, no dicen cómo juega.
 */
export function traits(
  season: MetricValues & { pos: Position | null },
  keys: string[],
  metrics: Record<string, Metric>,
  count = 3,
) {
  const ranked = keys.flatMap((key, i) => {
    const metric = metrics[key]!;
    const pct = season.pct[i] ?? null;
    const fine = (season.rel[i] ?? 0) >= LOW_RELIABILITY && !metric.lower_is_better;
    return pct !== null && fine && appliesTo(metric, season.pos) ? [{ key, pct }] : [];
  });
  return {
    best: ranked.filter((r) => r.pct >= 70).sort((a, b) => b.pct - a.pct).slice(0, count),
    worst: ranked.filter((r) => r.pct <= 30).sort((a, b) => a.pct - b.pct).slice(0, count),
  };
}
