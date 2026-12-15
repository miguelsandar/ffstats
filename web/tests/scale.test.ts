import { describe, expect, it } from "vitest";
import { formatMetric, formatValue, seasonLabel } from "@/lib/format";
import { linear, median, nearest, niceTicks, paddedExtent, placeLabels } from "@/lib/scale";
import type { Metric } from "@/lib/types";

describe("escalas", () => {
  it("elige marcas redondas dentro del rango", () => {
    expect(niceTicks(0.03, 0.52, 5)).toEqual([0.1, 0.2, 0.3, 0.4, 0.5]);
    expect(niceTicks(0, 200e6, 4)).toEqual([0, 50e6, 100e6, 150e6, 200e6]);
    expect(niceTicks(3, 3, 5)).toEqual([3]);
  });

  it("convierte en los dos sentidos y aguanta un rango vacío", () => {
    expect(linear(0, 10, 100, 0)(2)).toBe(80);
    expect(linear(5, 5, 0, 100)(5)).toBe(50);
    expect(paddedExtent([0, 1], 0.1)).toEqual([-0.1, 1.1]);
    expect(median([3, 1, 2])).toBe(2);
    expect(median([4, 1, 2, 3])).toBe(2.5);
  });

  it("encuentra la chapa más cercana, pero no las lejanas", () => {
    const spots = [{ x: 0, y: 0 }, { x: 10, y: 0 }];
    expect(nearest(spots, 7, 0, 20)).toBe(spots[1]);
    expect(nearest(spots, 100, 100, 20)).toBeNull();
  });

  it("los nombres no se pisan ni se salen del gráfico", () => {
    const box = { left: 0, right: 200, top: 0, bottom: 100 };
    const spots = [
      { x: 190, y: 50, label: "Kvaratskhelia" },
      { x: 50, y: 50, label: "Yamal" },
      { x: 50, y: 52, label: "Raphinha" },
    ];
    const labels = placeLabels(spots, spots, box, { limit: 3, radius: 5 });
    expect(labels[0]!.anchor).toBe("end"); // a la derecha no cabe
    expect(new Set(labels.map((l) => `${l.x},${l.y}`)).size).toBe(labels.length);
    expect(placeLabels(spots, spots, box, { limit: 1, radius: 5 })).toHaveLength(1);
  });

  it("los nombres respetan las zonas reservadas", () => {
    const box = { left: 0, right: 200, top: 0, bottom: 100 };
    const spots = [{ x: 50, y: 50, label: "Yamal" }];
    const reserved = [{ x0: 55, x1: 120, y0: 40, y1: 60 }];
    const [label] = placeLabels(spots, spots, box, { limit: 1, radius: 5, reserved });
    expect(label!.anchor).not.toBe("start"); // a la derecha está «mediana»
  });
});

describe("formato", () => {
  const metric = (label: string): Metric => ({
    label,
    description: "",
    category: "",
    scope: "campo",
    decimals: 2,
    lower_is_better: false,
  });

  it("escribe las cifras en español", () => {
    expect(formatMetric(0.456, metric("npxG"))).toBe("0,46");
    expect(formatMetric(-0.044, metric("npxG"))).toBe("−0,04");
    expect(formatMetric(-0.001, metric("npxG"))).toBe("0,00");
    expect(formatMetric(0.7213, metric("% de paradas"))).toBe("72,1 %");
    expect(formatMetric(null, metric("npxG"))).toBe("–");
  });

  it("abrevia el valor de mercado", () => {
    expect(formatValue(200e6)).toBe("200 M€");
    expect(formatValue(2.5e6)).toBe("2,5 M€");
    expect(formatValue(800e3)).toBe("800 mil €");
    expect(formatValue(null)).toBe("–");
    expect(seasonLabel(2025)).toBe("2025/26");
    expect(seasonLabel(1999)).toBe("1999/00");
  });
});
