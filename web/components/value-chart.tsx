"use client";

import { useState } from "react";
import { formatDate, formatValue } from "@/lib/format";
import { linear, niceTicks } from "@/lib/scale";
import type { Club } from "@/lib/types";
import { useWidth } from "@/lib/use-width";
import { ChapaArt } from "./chapa";

const HEIGHT = 280;

/** Valor de mercado en el tiempo. La última tasación lleva la chapa de su club. */
export function ValueChart({ history, club }: { history: [string, number][]; club: Club }) {
  const [frame, width] = useWidth();
  const [hovered, setHovered] = useState<number | null>(null);

  const times = history.map(([day]) => Date.parse(day));
  const peak = Math.max(...history.map(([, v]) => v));
  const box = { left: 64, right: width - 24, top: 34, bottom: HEIGHT - 28 };
  const sx = linear(times[0]!, times.at(-1)!, box.left, box.right);
  const sy = linear(0, peak, box.bottom, box.top);
  const points = history.map(([, value], i) => ({ x: sx(times[i]!), y: sy(value) }));
  const line = points.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join("");
  const last = points.at(-1)!;
  const years = [];
  for (let y = Number(history[0]![0].slice(0, 4)) + 1; y <= Number(history.at(-1)![0].slice(0, 4)); y++) {
    years.push({ y, x: sx(Date.parse(`${y}-01-01`)) });
  }
  const every = Math.ceil(years.length / Math.max(1, Math.floor((box.right - box.left) / 64)));
  const focus = hovered === null ? null : { ...points[hovered]!, day: history[hovered]![0], value: history[hovered]![1] };

  return (
    <div ref={frame} className="relative" style={{ height: HEIGHT }}>
      {width > 0 && (
        <svg
          width={width}
          height={HEIGHT}
          role="img"
          aria-label={`Valor de mercado desde ${formatDate(history[0]![0])} hasta ${formatDate(history.at(-1)![0])}. Máximo, ${formatValue(peak)}; último, ${formatValue(history.at(-1)![1])}.`}
          className="block touch-pan-y"
          onPointerMove={(e) => {
            const x = e.clientX - e.currentTarget.getBoundingClientRect().left;
            let best = 0;
            points.forEach((p, i) => {
              if (Math.abs(p.x - x) < Math.abs(points[best]!.x - x)) best = i;
            });
            setHovered(best);
          }}
          onPointerLeave={() => setHovered(null)}
        >
          {niceTicks(0, peak, 4).map((v) => (
            <g key={v}>
              <line x1={box.left} x2={box.right} y1={sy(v)} y2={sy(v)} className="stroke-line" />
              <text x={box.left - 10} y={sy(v)} textAnchor="end" dominantBaseline="central" className="nums fill-ink-2 text-xs">
                {v === 0 ? "0" : formatValue(v)}
              </text>
            </g>
          ))}
          {years.filter((_, i) => i % every === 0).map(({ y, x }) => (
            <text key={y} x={x} y={HEIGHT - 8} textAnchor="middle" className="nums fill-ink-2 text-xs">{y}</text>
          ))}
          <path d={`${line}L${last.x} ${box.bottom}L${points[0]!.x} ${box.bottom}Z`} className="fill-data/10" />
          <path d={line} fill="none" className="stroke-data" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
          {focus && (
            <>
              <line x1={focus.x} x2={focus.x} y1={box.top} y2={box.bottom} className="stroke-ink-2" />
              <circle cx={focus.x} cy={focus.y} r="5" className="fill-data stroke-page" strokeWidth="2" />
            </>
          )}
          <svg x={last.x - 13} y={last.y - 13} width="26" height="26" viewBox="0 0 100 100">
            <ChapaArt club={club} />
          </svg>
        </svg>
      )}
      {focus && (
        <div
          className="pointer-events-none absolute top-0 rounded-md bg-ink px-3 py-1.5 text-page"
          style={{ left: Math.min(Math.max(focus.x - 80, 0), width - 190) }}
        >
          <p className="font-bold whitespace-nowrap">{formatValue(focus.value)}</p>
          <p className="text-sm whitespace-nowrap">{formatDate(focus.day)}</p>
        </div>
      )}
    </div>
  );
}
