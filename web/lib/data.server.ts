import { readFileSync } from "node:fs";
import path from "node:path";
import type { Meta, PlayerFile, PlayersFile } from "./types";

/** Lectura de los JSON al construir la web (solo en componentes de servidor). */
const DIR = path.resolve(process.cwd(), "../data/web");
const read = <T>(file: string): T => JSON.parse(readFileSync(path.join(DIR, file), "utf8")) as T;

export const meta = read<Meta>("meta.json");
export const referenceSeason = meta.seasons.find((s) => s.is_reference)!;
export const players = read<PlayersFile>(`players_${referenceSeason.season}.json`);
export const readPlayer = (id: string) => read<PlayerFile>(`players/${id}.json`);
