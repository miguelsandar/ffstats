"use client";

import { type ReactNode, useId, useState } from "react";
import type { Metric } from "@/lib/types";

/** Nombre de una estadística con un «?» que despliega qué mide. También va en el móvil. */
export function MetricLabel({ metric, note }: { metric: Metric; note?: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  // La última palabra y el «?» no se separan nunca al partir la línea
  const words = metric.label.split(" ");
  const last = words.pop();
  return (
    <div>
      <p className="font-medium">
        {words.length > 0 && `${words.join(" ")} `}
        <span className="whitespace-nowrap">
          {last}
          <button
          type="button"
          aria-expanded={open}
          aria-controls={id}
          onClick={() => setOpen(!open)}
          className={`relative ml-1.5 inline-grid size-5 place-items-center rounded-full border align-text-bottom text-xs font-bold after:absolute after:-inset-2.5 ${open ? "border-ink bg-ink text-page" : "border-line text-ink-2 hover:border-ink-2 hover:text-ink"}`}
        >
          <span aria-hidden="true">?</span>
          <span className="sr-only">Qué mide {metric.label}</span>
          </button>
        </span>
      </p>
      {note}
      <p id={id} hidden={!open} className="mt-1 mb-2 max-w-[42ch] text-sm text-ink-2">
        {metric.description}.
      </p>
    </div>
  );
}
