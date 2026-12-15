import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { ChapaDefs } from "@/components/chapa";
import { Header } from "@/components/header";
import { referenceSeason } from "@/lib/data.server";
import { formatDate } from "@/lib/format";
import { share, SITE_URL } from "@/lib/site";
import "./globals.css";

export const metadata: Metadata = {
  ...share(
    "FFStats",
    "Cada jugador de las cinco grandes ligas, una chapa: mapa, buscador, fichas y comparador con estadísticas por 90 minutos.",
  ),
  title: { default: "FFStats", template: "%s | FFStats" },
  metadataBase: SITE_URL,
};

export const viewport: Viewport = {
  themeColor: "#0f4a2e",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body className="flex min-h-dvh flex-col">
        <ChapaDefs />
        <Header season={referenceSeason.season} />
        {/* Las páginas que acaban en tapete lo pegan al pie */}
        <main className="flex-1 pb-20 has-[>.felt:last-child]:pb-0">{children}</main>
        <footer className="border-t border-line">
          <div className="shell grid gap-2 py-8 text-sm text-ink-2 md:grid-cols-2 md:gap-10">
            <p className="max-w-prose">
              Estadísticas de {referenceSeason.credit}. Datos personales y valores de mercado de
              Transfermarkt (transfermarkt-datasets). Las métricas corregidas y los percentiles son
              cálculos propios.
            </p>
            <p className="max-w-prose">
              Proyecto personal sin ánimo de lucro, sin relación con los clubes ni con las ligas.
              Datos hasta el {formatDate(referenceSeason.last_match)}.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
