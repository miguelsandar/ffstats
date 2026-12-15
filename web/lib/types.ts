/** Formato de los JSON que escribe `ffstats export` (src/ffstats/export.py). */

export type Position = "POR" | "DFC" | "LAT" | "MC" | "EXT" | "DC";

export type KitPattern =
  | "solid"
  | "stripes"
  | "hoops"
  | "halves"
  | "diagonal"
  | "sleeves"
  | "band"
  | "sash"
  | "center"
  | "cross"
  | "chevron";

export interface Club {
  name: string;
  kit: KitPattern;
  colors: string[];
}

export interface Metric {
  label: string;
  description: string;
  category: string;
  scope: "campo" | "POR" | "todos";
  decimals: number;
  lower_is_better: boolean;
}

export interface Season {
  season: number;
  label: string;
  is_reference: boolean;
  is_current: boolean;
  source: string;
  last_match: string;
  credit: string;
  metrics: string[];
}

export interface Meta {
  generated_on: string;
  seasons: Season[];
  web_seasons: number[];
  leagues: { key: string; name: string }[];
  positions: Record<Position, string>;
  clubs: Record<string, Club>;
  metrics: Record<string, Metric>;
}

/** Listas paralelas a las métricas de la temporada. */
export interface MetricValues {
  raw: (number | null)[];
  adj: (number | null)[];
  pct: (number | null)[];
  pct_league: (number | null)[];
  rel: (number | null)[];
}

export interface SeasonRecord extends MetricValues {
  season: number;
  club: string;
  clubs: string[];
  league: string;
  pos: Position | null;
  age: number | null;
  matches: number;
  starts: number;
  minutes: number;
  goals: number;
  assists: number;
  value: number | null;
}

export interface Player extends SeasonRecord {
  id: string;
  slug: string;
  name: string;
  nat: string | null;
}

export interface PlayersFile {
  season: number;
  metrics: string[];
  players: Player[];
}

/** Lo que descarga el navegador: los jugadores con sus clubes (scripts/sync-data.mjs). */
export interface PlayersDownload extends PlayersFile {
  clubs: Record<string, Club>;
}

export interface PlayerFile {
  id: string;
  slug: string;
  name: string;
  born: string | null;
  nat: string | null;
  foot: string | null;
  height: number | null;
  seasons: SeasonRecord[];
  value_history: [string, number][];
}
