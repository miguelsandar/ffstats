"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { playerPath } from "@/lib/players";
import type { Club } from "@/lib/types";
import { Chapa } from "./chapa";
import { PlayerSearch } from "./player-search";

const LINKS = [
  ["/", "Mapa"],
  ["/buscador/", "Buscador"],
  ["/comparador/", "Comparador"],
  ["/metodo/", "Método"],
] as const;

const LOGO: Club = { name: "FFStats", kit: "solid", colors: ["#FFC928", "#14231B"] };

export function Header({ season }: { season: number }) {
  const pathname = usePathname();
  const router = useRouter();
  return (
    <header className="bg-felt-deep text-chalk">
      <div className="shell flex flex-wrap items-center gap-x-8 gap-y-3 py-3">
        <Link href="/" className="flex items-center gap-2.5 rounded-sm">
          <Chapa club={LOGO} text="FF" size={40} />
          <span className="text-xl font-extrabold [font-stretch:115%]">FFStats</span>
        </Link>
        <nav aria-label="Principal" className="order-3 -mx-2 w-full md:order-none md:w-auto">
          <ul className="flex gap-1">
            {LINKS.map(([href, label]) => {
              const here = pathname === href;
              return (
                <li key={href}>
                  <Link
                    href={href}
                    aria-current={here ? "page" : undefined}
                    className={`block rounded-sm px-2 py-2 font-medium sm:px-3 ${here ? "bg-pop text-pop-ink" : "hover:bg-felt"}`}
                  >
                    {label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        <PlayerSearch
          season={season}
          label="Buscar un jugador"
          className="ml-auto w-full max-w-72 min-w-0 flex-1"
          onPick={(p) => router.push(playerPath(p))}
        />
      </div>
    </header>
  );
}
