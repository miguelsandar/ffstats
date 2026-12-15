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
    "Los jugadores de las cinco grandes ligas en chapas: mapa, buscador, fichas y comparador con estadísticas por 90 minutos.",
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
              Transfermarkt, vía transfermarkt-datasets. Las cifras corregidas, los percentiles y la
              fiabilidad son cálculos propios. Datos hasta el{" "}
              {formatDate(referenceSeason.last_match)}.
            </p>
            <p className="max-w-prose">
              Proyecto personal y sin ánimo de lucro de Miguel Sandar (
              <a
                className="underline underline-offset-2 hover:text-ink"
                href="https://github.com/miguelsandar/ffstats"
              >
                código en GitHub
              </a>
              ). Sin relación con clubes, ligas ni proveedores de datos. Los nombres de clubes y
              competiciones pertenecen a sus titulares, y las chapas usan sus colores, no sus escudos.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
