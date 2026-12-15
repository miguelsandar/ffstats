import type { Club } from "./types";

/** Una chapa de verdad tiene 21 dientes. */
const TEETH = 21;

/** Contorno dentado de la chapa en una caja de 100 × 100. */
export const CRIMPED_EDGE = (() => {
  const steps = TEETH * 8;
  const points = Array.from({ length: steps }, (_, i) => {
    const angle = (i / steps) * 2 * Math.PI;
    const r = 46.4 + 2.8 * Math.cos(TEETH * angle);
    return `${(50 + r * Math.sin(angle)).toFixed(1)} ${(50 - r * Math.cos(angle)).toFixed(1)}`;
  });
  return `M${points.join("L")}Z`;
})();

const channels = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

/** Luminancia relativa (WCAG), de 0 (negro) a 1 (blanco). */
export function luminance(hex: string): number {
  const [r, g, b] = channels(hex).map((c) => {
    const x = c / 255;
    return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function darken(hex: string, amount: number): string {
  return `#${channels(hex)
    .map((c) => Math.round(c * (1 - amount)).toString(16).padStart(2, "0"))
    .join("")}`;
}

const contrast = (a: number, b: number) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
const DARK = "#14231B";
const LIGHT = "#FFFFFF";

/** Color del texto sobre la camiseta: el que mejor se lee en el peor de sus colores. */
export function lettering(club: Club): { fill: string; outline: string } {
  const visible = club.kit === "solid" ? club.colors.slice(0, 1) : club.colors;
  const worst = (ink: string) =>
    Math.min(...visible.map((c) => contrast(luminance(c), luminance(ink))));
  return worst(LIGHT) >= worst(DARK)
    ? { fill: LIGHT, outline: DARK }
    : { fill: DARK, outline: LIGHT };
}

/** "Lamine Yamal" → LY; "Pedri" → PE; "Virgil van Dijk" → VD. */
export function initials(name: string): string {
  const words = name.split(/[\s-]+/).filter(Boolean);
  if (words.length < 2) return name.slice(0, 2).toUpperCase();
  return (words[0]![0]! + words.at(-1)![0]!).toUpperCase();
}
