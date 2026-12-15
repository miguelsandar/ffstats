#!/usr/bin/env bash
# Publica la web en GitHub Pages: la construye bajo /ffstats y sube out/ a la rama gh-pages.
# Los datos no están en el repositorio, así que antes hay que ejecutar `uv run ffstats export`.
set -euo pipefail
cd "$(dirname "$0")/.."

remote=$(git remote get-url origin)
commit=$(git rev-parse --short HEAD)

BASE_PATH=/ffstats SITE_URL=https://miguelsandar.github.io/ffstats npm run build
touch out/.nojekyll # sin él, GitHub Pages no sirve la carpeta _next

# La rama gh-pages es solo el resultado: un commit nuevo en cada publicación
cd out
git init -q -b gh-pages
git add -A
git commit -q -m "Deploy ${commit}"
git push -f "$remote" gh-pages
rm -rf .git
