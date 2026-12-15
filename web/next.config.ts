import path from "node:path";
import type { NextConfig } from "next";

// En GitHub Pages la web cuelga de /ffstats (scripts/deploy.sh); en local, de la raíz
const basePath = process.env.BASE_PATH ?? "";

const config: NextConfig = {
  output: "export", // web estática: solo ficheros, sin servidor
  trailingSlash: true,
  basePath,
  // Lo que el navegador pide a mano (los JSON de public/) también lleva el prefijo
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
  // Sin esto, Next crea y reescribe un AGENTS.md en cada arranque
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: { root: path.resolve(import.meta.dirname) },
};

export default config;
