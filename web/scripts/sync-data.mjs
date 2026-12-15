// Prepara en public/ lo que la web pide desde el navegador: los jugadores de la temporada y,
// en el mismo fichero, los clubes (para pintar las chapas sin repetirlos en cada página). Las
// fichas no hacen falta: se leen al construir. Los datos los genera `uv run ffstats export`.
import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";

const source = path.resolve(import.meta.dirname, "../../data/web");
const target = path.resolve(import.meta.dirname, "../public/data");

let meta;
try {
  meta = JSON.parse(await readFile(path.join(source, "meta.json"), "utf8"));
} catch {
  console.error("No hay datos en data/web/. Ejecuta antes: uv run ffstats export");
  process.exit(1);
}
const season = meta.seasons.find((s) => s.is_reference).season;
const file = `players_${season}.json`;
const players = JSON.parse(await readFile(path.join(source, file), "utf8"));
await rm(target, { recursive: true, force: true });
await mkdir(target, { recursive: true });
await writeFile(path.join(target, file), JSON.stringify({ ...players, clubs: meta.clubs }));
console.log(`Datos copiados a public/data (temporada ${season})`);
