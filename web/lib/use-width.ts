"use client";

import { useCallback, useState } from "react";

/**
 * Tamaño del elemento para dibujar los gráficos en píxeles reales. Se mide nada más montar y no
 * solo con el ResizeObserver, que espera a que la página se pinte: en una pestaña de fondo el
 * gráfico se quedaría sin dibujar.
 */
export function useWidth() {
  const [size, setSize] = useState({ width: 0, height: 0 });
  const ref = useCallback((node: HTMLElement | null) => {
    if (!node) return;
    const measure = () =>
      setSize((s) =>
        s.width === node.clientWidth && s.height === node.clientHeight
          ? s
          : { width: node.clientWidth, height: node.clientHeight },
      );
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return [ref, size.width, size.height] as const;
}
