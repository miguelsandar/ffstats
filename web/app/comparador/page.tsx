import type { Metadata } from "next";
import { Suspense } from "react";
import { Comparator, type Suggestion } from "@/components/comparator";
import { meta, players, referenceSeason } from "@/lib/data.server";
import { sortPlayers } from "@/lib/players";
import type { Position } from "@/lib/types";
import { share } from "@/lib/site";

export const metadata: Metadata = share(
  "Comparador",
  "Compara hasta cuatro jugadores de las cinco grandes ligas, estadística a estadística.",
);

/** Los tres primeros de un puesto en una estadística. */
function leaders(title: string, pos: Position, metric: string): Suggestion {
  const index = players.metrics.indexOf(metric);
  const ranked = players.players.filter((p) => p.pos === pos && p.pct[index] !== null);
  return {
    title,
    players: sortPlayers(ranked, players.metrics, metric, false, false)
      .slice(0, 3)
      .map(({ id, name, club }) => ({ id, name, club })),
  };
}

export default function ComparatorPage() {
  const { clubs, leagues, metrics } = meta;
  return (
    <div className="shell pt-10">
      <h1 className="wide text-4xl md:text-5xl">Comparador</h1>
      <p className="mt-3 mb-8 max-w-[60ch] text-ink-2">
        Pon hasta cuatro jugadores en la misma tira y zanjad el debate del grupo (o empezad otro).
        Temporada {referenceSeason.label}.
      </p>
      <Suspense fallback={<div className="h-[40rem]" />}>
        <Comparator
          season={referenceSeason.season}
          metrics={referenceSeason.metrics}
          meta={{ clubs, leagues, metrics }}
          suggestions={[
            leaders("Delanteros con más peligro", "DC", "npxg"),
            leaders("Extremos más decisivos", "EXT", "npxg_xa"),
            leaders("Centrocampistas que más crean", "MC", "xa"),
          ]}
        />
      </Suspense>
    </div>
  );
}
