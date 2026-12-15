"use client";

import { useEffect, useState } from "react";
import type { PlayersDownload } from "./types";

const requests = new Map<number, Promise<PlayersDownload>>();

/** Una sola descarga por temporada, compartida por todos los componentes de la página. */
export function fetchPlayers(season: number): Promise<PlayersDownload> {
  let request = requests.get(season);
  if (!request) {
    request = fetch(`${process.env.NEXT_PUBLIC_BASE_PATH}/data/players_${season}.json`).then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json() as Promise<PlayersDownload>;
    });
    request.catch(() => requests.delete(season)); // que se pueda reintentar
    requests.set(season, request);
  }
  return request;
}

export function usePlayers(season: number, enabled = true) {
  const [data, setData] = useState<PlayersDownload | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    fetchPlayers(season).then(
      (d) => alive && setData(d),
      () => alive && setFailed(true),
    );
    return () => {
      alive = false;
    };
  }, [season, enabled]);
  return { data, failed };
}
