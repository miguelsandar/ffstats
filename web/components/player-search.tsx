"use client";

import { useId, useMemo, useState } from "react";
import { POSITION_NAME, searchPlayers } from "@/lib/players";
import type { Player } from "@/lib/types";
import { usePlayers } from "@/lib/use-players";
import { Chapa } from "./chapa";

interface Props {
  season: number;
  onPick: (player: Player) => void;
  label: string;
  placeholder?: string;
  className?: string;
}

/** Buscador por nombre con sugerencias. Descarga los jugadores la primera vez que se usa. */
export function PlayerSearch({ season, onPick, label, placeholder, className }: Props) {
  const id = useId();
  const [used, setUsed] = useState(false);
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const { data, failed } = usePlayers(season, used);
  const results = useMemo(() => (data ? searchPlayers(data.players, text) : []), [data, text]);
  const showing = open && text.trim() !== "";

  function pick(player: Player | undefined) {
    if (!player) return;
    setText("");
    setOpen(false);
    onPick(player);
  }

  return (
    <div className={`relative ${className ?? ""}`}>
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <input
        id={id}
        type="text"
        role="combobox"
        autoComplete="off"
        spellCheck={false}
        aria-expanded={showing}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        aria-activedescendant={showing && results[active] ? `${id}-${active}` : undefined}
        placeholder={placeholder ?? label}
        className="control w-full"
        value={text}
        onFocus={() => {
          setUsed(true);
          setOpen(true);
        }}
        onBlur={() => setOpen(false)}
        onChange={(e) => {
          setText(e.target.value);
          setActive(0);
          setOpen(true);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
          else if (e.key === "Enter") {
            e.preventDefault();
            pick(results[active]);
          } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            const step = e.key === "ArrowDown" ? 1 : -1;
            if (results.length) setActive((active + step + results.length) % results.length);
          }
        }}
      />
      {showing && (
        <ul
          id={`${id}-list`}
          role="listbox"
          aria-label={label}
          className="absolute inset-x-0 top-full z-30 mt-1 overflow-hidden rounded-md border-[1.5px] border-line bg-panel py-1 text-ink shadow-lg"
        >
          {results.map((p, i) => (
            <li
              key={p.id}
              id={`${id}-${i}`}
              role="option"
              aria-selected={i === active}
              className={`flex cursor-pointer items-center gap-3 px-3 py-1.5 ${i === active ? "bg-pop text-pop-ink" : ""}`}
              onMouseEnter={() => setActive(i)}
              onMouseDown={(e) => {
                e.preventDefault(); // antes de que el campo pierda el foco
                pick(p);
              }}
            >
              <Chapa club={data!.clubs[p.club]!} size={30} />
              <span className="min-w-0">
                <span className="block truncate font-semibold">{p.name}</span>
                <span className="block truncate text-sm opacity-80">
                  {data!.clubs[p.club]!.name}
                  {p.pos && `, ${POSITION_NAME[p.pos].toLowerCase()}`}
                </span>
              </span>
            </li>
          ))}
          {results.length === 0 && (
            <li className="px-3 py-2 text-ink-2">
              {failed
                ? "No se han podido cargar los datos: el balón se ha ido a la grada. Recarga la página y sacamos de nuevo."
                : data
                  ? "Nadie con ese nombre esta temporada. Prueba solo con el apellido."
                  : "Buscando…"}
            </li>
          )}
        </ul>
      )}
    </div>
  );
}
