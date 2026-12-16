"use client";

import { useSearchParams } from "next/navigation";
import { useCallback } from "react";

/** Filtros guardados en la URL, para poder compartir lo que se está viendo. */
export function useQuery() {
  const params = useSearchParams();
  const set = useCallback((changes: Record<string, string | null>) => {
    const next = new URLSearchParams(window.location.search);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null || value === "") next.delete(key);
      else next.set(key, value);
    }
    // La ruta del navegador, no la de usePathname(): esa no lleva el basePath (/ffstats) y
    // la dirección dejaría de existir al recargar o compartir.
    const path = window.location.pathname;
    const query = next.toString();
    window.history.replaceState(null, "", query ? `${path}?${query}` : path);
  }, []);
  return [params, set] as const;
}
