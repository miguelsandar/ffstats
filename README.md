# FFStats

[![CI](https://github.com/miguelsandar/ffstats/actions/workflows/ci.yml/badge.svg)](https://github.com/miguelsandar/ffstats/actions/workflows/ci.yml)

**Every player in Europe's top five leagues as a bottle cap in their club's colours, placed on the map by what they did on the pitch.**

**[Open the live site → miguelsandar.github.io/ffstats](https://miguelsandar.github.io/ffstats/)** (in Spanish)

[![The FFStats map: every winger in the top five leagues as a bottle cap in their club's kit, placed by non-penalty expected goals and expected assists per 90 minutes](docs/img/map.png)](https://miguelsandar.github.io/ffstats/)

FFStats is a personal, non-commercial football analytics project. A Python and SQL pipeline turns free public data into a dimensional model, corrects per-90 rates for small samples, and publishes a static website to explore the 2,691 players of the 2025/26 season.

<p align="center">
  <img src="docs/img/axes.gif" width="800" alt="Bottle caps sliding to their new places as the map's axes change">
</p>

## What the site does

- **Map.** Pick a position and two stats, and every cap slides to its place. Highlight a club to find its players.
- **Finder.** Filter by position, league, age, market value, minutes and up to four percentile conditions, and sort by any column.
- **Player profiles.** Strengths and weaknesses at a glance, percentile lanes for every stat and season since 2017/18, market value history and career table.
- **Comparator.** Up to four players on the same lanes.

Filters and comparisons are kept in the URL, so any search or comparison can be shared with a link.

| Player profile | Comparator |
|---|---|
| ![Lamine Yamal's profile: bottle cap in Barcelona's kit, strengths, and percentile lanes where each cap shows the percentile](docs/img/player.png) | ![Yamal, Olise and Saka compared stat by stat, each cap marked with the player's initials](docs/img/comparator.png) |

## How it works

```mermaid
flowchart LR
    subgraph sources["Free sources"]
        U["Understat xG<br/>via xGTables.io"]
        T["Transfermarkt<br/>via transfermarkt-datasets"]
    end
    U --> B[("Bronze<br/>raw files by date")]
    T --> B
    B --> S[("Silver<br/>typed Parquet<br/>+ id crosswalk")]
    S --> D["dbt + DuckDB<br/>models and data tests"]
    D --> G[("Gold<br/>star schema<br/>+ shrunk metrics")]
    G --> J["JSON export"]
    J --> W["Next.js static site<br/>on GitHub Pages"]
```

1. **Bronze.** Raw files are stored exactly as downloaded, partitioned by extraction date, so any step can be rerun from history.
2. **Silver.** Polars turns each source into typed Parquet tables. A crosswalk links Understat and Transfermarkt players, clubs and matches: 99.96 % of minutes are matched, and the matches are checked against goals.
3. **Gold.** dbt builds a star schema in DuckDB: player, club, league and season dimensions (with an SCD type 2 player history), match, shot and season facts, and 169 data-quality tests.
4. **Metrics.** Per-90 rates are shrunk towards the position mean with empirical-Bayes credibility, $\tilde{x} = (x + \kappa\mu) / (m + \kappa)$, with κ estimated for each metric and position. Percentiles compare each player with everyone in the same position across the five leagues (450 minutes or more).
5. **Web.** The gold layer is exported to JSON. Next.js renders one static page per player, and the map, finder and comparator share a single 1.7 MB download.

The shrinkage is validated on held-out seasons. When predicting next season's rate, the shrunk value beats the raw rate in all 63 metric × position cases. The same test shows the limits: finishing and goalkeeper save rates predict next season no better than the position average, so the site flags them as unreliable. Details in the [methodology](docs/metodologia.md) (Spanish).

## Key figures

| | |
|---|---|
| Seasons | 9 with xG data (2017/18 to 2025/26), plus 2026/27 from ESPN, not published yet |
| Matches and shots | 16,111 matches and 404,038 shots |
| Players | 8,278 in the model; 2,691 with a profile page for 2025/26 |
| Clubs | 158 kits drawn as bottle caps |
| Tests | 169 dbt data tests, 43 Python tests and 25 web tests, run in CI |

## Design: bottle caps

Player photos and club crests can't be used without a licence, and a stats site without faces feels cold. So FFStats borrows the bottle cap football game played on school desks. Each player is a cap painted with their club's kit (stripes, hoops, halves, sash…), and the charts are the green felt table. The caps do a job: on a profile, the number on the cap is the percentile, and in the comparator it shows the player's initials. Colour is never the only cue, the site has light and dark themes, and it respects reduced motion. More in the [design notes](docs/web.md) (Spanish).

## Tech stack

- **Data:** Python 3.12, uv, httpx, Polars, DuckDB, dbt-core with dbt-duckdb, NumPy and SciPy, RapidFuzz for name matching, pytest, ruff.
- **Web:** Next.js 16 (static export), React 19, TypeScript, Tailwind CSS 4, hand-written SVG charts, Vitest, ESLint.
- **CI/CD:** GitHub Actions checks both halves on every push. The site is deployed to GitHub Pages.

## Run it locally

Requirements: [uv](https://docs.astral.sh/uv/) and Node 24 or later.

```bash
uv sync                  # Python 3.12 and dependencies
uv run pytest            # tests
uv run ffstats run       # sources → bronze → silver → crosswalk → gold → data/web/
```

The first run downloads every source and takes a while. Each step can also run alone (`uv run ffstats --help`). Then start the site:

```bash
cd web
npm install
npm run dev              # http://localhost:3000
```

`npm run deploy` builds the site under `/ffstats` and pushes it to the `gh-pages` branch.

## Repository layout

```
src/ffstats/      pipeline package: ingestion, silver, crosswalk, validation and export
transform/        dbt project: staging, intermediate and mart models, seeds and data tests
config/           leagues, club kits and country names
web/              Next.js site
tests/            pytest suite
docs/             project plan, methodology and design notes (in Spanish)
scripts/spikes/   phase 0 checks of each data source
```

Project documentation (in Spanish): [plan](docs/PROYECTO.md) · [methodology](docs/metodologia.md) · [data architecture](docs/arquitectura-datos.md) · [identity crosswalk](docs/cruce-identidades.md) · [source evaluation](docs/fase0-fuentes.md) · [web](docs/web.md)

## Data sources and attribution

| Source | Used for | On the site |
|---|---|---|
| [Understat](https://understat.com), via [xGTables.io](https://www.xgtables.io) | Shot-level xG and match stats, 2017/18 to 2025/26 | Yes, as per-90 metrics and percentiles |
| [Transfermarkt](https://www.transfermarkt.com), via [transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) (CC0) | Players, clubs and market values | Yes |
| ESPN | 2026/27 line-ups and match stats | Not yet: its terms are under review |
| Sportmonks, via xGTables.io | A single snapshot, used only to validate ESPN minutes | No |
| StatsBomb Open Data, API-Football | Evaluated in phase 0 | No |

FFStats is a non-commercial personal project with no connection to any club, league or data provider. The repository holds no raw data, and each source keeps its own terms of use. Club colours are drawn as simple patterns: no crests or player photos are used.

## License

The code is released under the [MIT License](LICENSE). The data belongs to its owners.
