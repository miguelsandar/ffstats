import type { Metadata } from "next";

/** Dirección pública de la web, para los enlaces absolutos (vista previa al compartir). */
export const SITE_URL = new URL(`${(process.env.SITE_URL ?? "http://localhost:3000").replace(/\/$/, "")}/`);

const IMAGE = {
  url: "og.png",
  width: 1200,
  height: 630,
  alt: "Mapa de FFStats: cada jugador es una chapa con la camiseta de su equipo",
};

/** Título, descripción y vista previa al compartir un enlace (WhatsApp, LinkedIn, X…). */
export function share(title: string, description: string): Metadata {
  return {
    title,
    description,
    openGraph: { title, description, siteName: "FFStats", locale: "es_ES", type: "website", images: [IMAGE] },
    twitter: { card: "summary_large_image", title, description, images: [IMAGE] },
  };
}
