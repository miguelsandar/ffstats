import type { Metric } from "@/lib/types";

/** Desplegable de métricas, agrupadas por categoría. */
export function MetricSelect({ label, value, options, metrics, onChange, onFelt = false, hideLabel = false }: {
  label: string;
  value: string;
  options: string[];
  metrics: Record<string, Metric>;
  onChange: (metric: string) => void;
  onFelt?: boolean;
  hideLabel?: boolean;
}) {
  const categories = [...new Set(options.map((m) => metrics[m]!.category))];
  return (
    <label className="block">
      <span className={hideLabel ? "sr-only" : `mb-1 block text-sm ${onFelt ? "text-chalk-2" : "text-ink-2"}`}>
        {label}
      </span>
      <select
        className={`control max-w-full ${onFelt ? "border-transparent" : ""}`}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {categories.map((category) => (
          <optgroup key={category} label={category}>
            {options
              .filter((m) => metrics[m]!.category === category)
              .map((m) => (
                <option key={m} value={m}>
                  {metrics[m]!.label}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
    </label>
  );
}
