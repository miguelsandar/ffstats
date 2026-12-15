import type { Metric } from "./types";

const number = (digits: number) =>
  new Intl.NumberFormat("es-ES", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    useGrouping: "always",
  });
const formats = [0, 1, 2, 3].map(number);

export const formatInt = (x: number) => formats[0]!.format(x);

/** 72 % para las proporciones y 0,46 para lo demás. */
export function formatMetric(x: number | null, metric: Metric): string {
  if (x === null) return "–";
  if (metric.label.startsWith("%")) return `${formats[1]!.format(x * 100)} %`;
  const text = formats[Math.min(metric.decimals, 3)]!.format(x);
  return /^-[0,]+$/.test(text) ? text.slice(1) : text.replace("-", "−"); // nunca "-0,00"
}

/** 200 M€, 2,5 M€, 800 mil €. */
export function formatValue(euros: number | null): string {
  if (euros === null) return "–";
  if (euros >= 1e6) {
    const millions = euros / 1e6;
    return `${formats[Number.isInteger(millions) || millions >= 100 ? 0 : 1]!.format(millions)} M€`;
  }
  return `${formatInt(Math.round(euros / 1000))} mil €`;
}

export const seasonLabel = (season: number) =>
  `${season}/${String((season + 1) % 100).padStart(2, "0")}`;

export const formatDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("es-ES", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
