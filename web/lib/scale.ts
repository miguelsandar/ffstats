/** Marcas redondas (1, 2 o 5 × 10ⁿ) que cubren el rango. */
export function niceTicks(min: number, max: number, count: number): number[] {
  if (!(max > min)) return [min];
  const rough = (max - min) / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rough * 0.99)!;
  const first = Math.ceil(min / step - 1e-9);
  const last = Math.floor(max / step + 1e-9);
  return Array.from({ length: last - first + 1 }, (_, i) => Number(((first + i) * step).toFixed(10)));
}

export const linear =
  (d0: number, d1: number, r0: number, r1: number) =>
  (x: number): number =>
    d1 === d0 ? (r0 + r1) / 2 : r0 + ((x - d0) / (d1 - d0)) * (r1 - r0);

/** Rango de los datos con un margen a cada lado. */
export function paddedExtent(values: number[], padding = 0.06): [number, number] {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const margin = (max - min || 1) * padding;
  return [min - margin, max + margin];
}

export function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = sorted.length >> 1;
  return sorted.length % 2 ? sorted[mid]! : (sorted[mid - 1]! + sorted[mid]!) / 2;
}

export interface Spot {
  x: number;
  y: number;
}

/** Punto más cercano al cursor, si está a menos de `reach` píxeles. */
export function nearest<T extends Spot>(spots: T[], x: number, y: number, reach: number): T | null {
  let best: T | null = null;
  let bestDistance = reach * reach;
  for (const spot of spots) {
    const distance = (spot.x - x) ** 2 + (spot.y - y) ** 2;
    if (distance <= bestDistance) {
      best = spot;
      bestDistance = distance;
    }
  }
  return best;
}

export interface Area {
  x0: number;
  x1: number;
  y0: number;
  y1: number;
}

export interface Label<T> {
  spot: T;
  x: number;
  y: number;
  anchor: "start" | "end" | "middle";
}

/**
 * Nombres que caben en el gráfico sin pisarse. Recorre los candidatos por orden de interés y
 * prueba cada uno a la derecha, a la izquierda, encima y debajo de su chapa.
 */
export function placeLabels<T extends Spot & { label: string }>(
  candidates: T[],
  spots: Spot[],
  box: { left: number; right: number; top: number; bottom: number },
  { limit, radius, charWidth = 6.6, height = 14, reserved = [] }: {
    limit: number;
    radius: number;
    charWidth?: number;
    height?: number;
    /** Zonas ya ocupadas por otros textos del gráfico. */
    reserved?: Area[];
  },
): Label<T>[] {
  const taken: Area[] = [...reserved];
  const labels: Label<T>[] = [];
  for (const spot of candidates) {
    if (labels.length >= limit) break;
    const width = spot.label.length * charWidth;
    const gap = radius + 4;
    const options: Label<T>[] = [
      { spot, x: spot.x + gap, y: spot.y, anchor: "start" },
      { spot, x: spot.x - gap, y: spot.y, anchor: "end" },
      { spot, x: spot.x, y: spot.y - gap - height / 2, anchor: "middle" },
      { spot, x: spot.x, y: spot.y + gap + height / 2, anchor: "middle" },
    ];
    for (const option of options) {
      const x0 = option.x - (option.anchor === "start" ? 0 : option.anchor === "end" ? width : width / 2);
      const area = { x0, x1: x0 + width, y0: option.y - height / 2, y1: option.y + height / 2 };
      const fits =
        area.x0 >= box.left && area.x1 <= box.right && area.y0 >= box.top && area.y1 <= box.bottom;
      const free = taken.every(
        (t) => area.x1 < t.x0 || area.x0 > t.x1 || area.y1 < t.y0 || area.y0 > t.y1,
      );
      const clear = spots.every(
        (s) =>
          s === spot ||
          s.x + radius < area.x0 ||
          s.x - radius > area.x1 ||
          s.y + radius < area.y0 ||
          s.y - radius > area.y1,
      );
      if (fits && free && clear) {
        taken.push(area);
        labels.push(option);
        break;
      }
    }
  }
  return labels;
}
