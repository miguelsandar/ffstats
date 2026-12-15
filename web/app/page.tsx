import { Suspense } from "react";
import { PlayerMap } from "@/components/player-map";
import { meta, players, referenceSeason } from "@/lib/data.server";
import { formatInt } from "@/lib/format";

export default function Home() {
  const { clubs, leagues, metrics, positions } = meta;
  return (
    <div className="felt">
      <div className="shell pt-6 pb-12 md:pt-8">
        <h1 className="wide text-[clamp(2.2rem,5vw,3.5rem)]">Cada jugador, una chapa</h1>
        <p className="mt-3 max-w-[64ch] text-chalk-2 lg:max-w-none lg:text-lg">
          {formatInt(players.players.length)} jugadores de las cinco grandes ligas en la{" "}
          {referenceSeason.label}, colocados por lo que hicieron en el campo. Pulsa una chapa para
          abrir su ficha.
        </p>
        <div className="mt-5">
          <Suspense fallback={<div className="h-[640px]" />}>
            <PlayerMap
              season={referenceSeason.season}
              metrics={referenceSeason.metrics}
              meta={{ clubs, leagues, metrics, positions }}
            />
          </Suspense>
        </div>
        <p className="mt-4 max-w-[70ch] text-sm text-chalk-2">
          Solo salen jugadores con 450 minutos o más. Las cifras van por 90 minutos y corregidas
          según lo jugado, para que dos buenos partidos no pesen como una temporada entera.
        </p>
      </div>
    </div>
  );
}
