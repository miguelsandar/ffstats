import type { Metadata } from "next";
import { Suspense } from "react";
import { Finder } from "@/components/finder";
import { meta, referenceSeason } from "@/lib/data.server";
import { share } from "@/lib/site";

export const metadata: Metadata = share(
  "Buscador",
  "Filtra jugadores de las cinco grandes ligas por puesto, edad, valor y rendimiento.",
);

export default function FinderPage() {
  const { clubs, leagues, metrics, positions } = meta;
  return (
    <div className="shell pt-10">
      <h1 className="wide text-4xl md:text-5xl">Buscador</h1>
      <p className="mt-3 mb-8 max-w-[60ch] text-ink-2">
        Filtra por lo que necesitas y pulsa una columna para ordenar. Marca hasta cuatro jugadores
        para compararlos. Temporada {referenceSeason.label}.
      </p>
      <Suspense fallback={<div className="h-[60rem]" />}>
        <Finder
          season={referenceSeason.season}
          metrics={referenceSeason.metrics}
          meta={{ clubs, leagues, metrics, positions }}
        />
      </Suspense>
    </div>
  );
}
