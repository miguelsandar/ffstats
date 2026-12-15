import type { Metadata } from "next";
import Link from "next/link";
import { Chapa } from "@/components/chapa";
import { SeasonPanel } from "@/components/season-panel";
import { ValueChart } from "@/components/value-chart";
import { meta, players, readPlayer, referenceSeason } from "@/lib/data.server";
import { initials } from "@/lib/chapa";
import { formatDate, formatInt, formatValue, seasonLabel } from "@/lib/format";
import { playerParam, POSITION_NAME, traits } from "@/lib/players";
import { share } from "@/lib/site";
import type { PlayerFile } from "@/lib/types";

type Props = { params: Promise<{ jugador: string }> };

const FOOT: Record<string, string> = { left: "Izquierdo", right: "Derecho", both: "Los dos" };
const ids = new Map(players.players.map((p) => [playerParam(p), p.id]));

export const dynamicParams = false;
export const generateStaticParams = () => [...ids.keys()].map((jugador) => ({ jugador }));

/** Temporadas con las mismas estadísticas que la de referencia (Understat), de nueva a vieja. */
const comparableSeasons = (player: PlayerFile) =>
  player.seasons.filter((s) => s.season <= referenceSeason.season).toReversed();

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const player = readPlayer(ids.get((await params).jugador)!);
  const latest = comparableSeasons(player)[0]!;
  const club = meta.clubs[latest.club]!.name;
  return share(
    `${player.name} (${club})`,
    `${[club, latest.pos && POSITION_NAME[latest.pos].toLowerCase()].filter(Boolean).join(", ")}. Percentiles en su puesto, trayectoria y valor de mercado de ${player.name}.`,
  );
}

export default async function PlayerPage({ params }: Props) {
  const player = readPlayer(ids.get((await params).jugador)!);
  const seasons = comparableSeasons(player);
  const latest = seasons[0]!;
  const club = meta.clubs[latest.club]!;
  const leagues = Object.fromEntries(meta.leagues.map((l) => [l.key, l.name]));
  const lastValue = player.value_history.at(-1)?.[1] ?? null;
  // Solo viajan al navegador los clubes y las métricas que usa esta ficha
  const clubs = Object.fromEntries(
    seasons.flatMap((s) => [s.club, ...s.clubs]).map((id) => [id, meta.clubs[id]!]),
  );
  const metrics = Object.fromEntries(referenceSeason.metrics.map((m) => [m, meta.metrics[m]!]));
  const { best, worst } = traits(latest, referenceSeason.metrics, metrics);
  const facts: [string, string | null][] = [
    ["Puesto", latest.pos && POSITION_NAME[latest.pos]],
    ["Nacimiento", player.born && formatDate(player.born)],
    ["País", player.nat],
    ["Pie", player.foot && (FOOT[player.foot] ?? null)],
    ["Altura", player.height ? `${(player.height / 100).toFixed(2).replace(".", ",")} m` : null],
    ["Valor", lastValue === null ? null : formatValue(lastValue)],
  ];

  return (
    <>
      <div className="felt relative overflow-hidden">
        <div className="shell relative flex flex-col gap-x-16 gap-y-4 pb-10 md:flex-row md:items-center md:py-14">
          <div className="relative grid h-52 shrink-0 place-items-center md:size-56">
            {/* La chapa espera el saque en el círculo central */}
            <svg className="pointer-events-none absolute top-1/2 left-1/2 h-[60rem] w-[27rem] -translate-1/2 rotate-90 max-md:scale-[0.56] max-md:[&_path]:stroke-[3.5] md:rotate-0" viewBox="0 0 270 600" aria-hidden="true">
              <g fill="none" className="stroke-chalk/35" strokeWidth="2">
                <circle cx="135" cy="300" r="100" />
                <path d="M135 0V600" />
              </g>
            </svg>
            <Chapa club={club} text={initials(player.name)} size={176} className="relative size-28 drop-shadow-lg md:size-44" />
          </div>
          <div className="relative min-w-0">
            <p className="text-lg text-chalk-2">
              {club.name}, {leagues[latest.league]}
            </p>
            <h1 className="wide mt-1 text-[clamp(2.2rem,5.5vw,4.25rem)] break-words">{player.name}</h1>
            <dl className="mt-6 flex flex-wrap gap-x-8 gap-y-4">
              {facts.filter(([, value]) => value).map(([label, value]) => (
                <div key={label}>
                  <dt className="text-sm text-chalk-2">{label}</dt>
                  <dd className="text-lg font-semibold">{value}</dd>
                </div>
              ))}
            </dl>
            {latest.pos && (best.length > 0 || worst.length > 0) && (
              <div className="mt-6">
                <dl className="grid grid-cols-[auto_1fr] items-center gap-x-5 gap-y-2">
                  {([["Destaca en", best], ["Flojea en", worst]] as const).map(([title, items]) =>
                    items.length > 0 ? (
                      <div key={title} className="contents">
                        <dt className="text-sm text-chalk-2">{title}</dt>
                        <dd>
                          <ul className="flex flex-wrap gap-x-5 gap-y-1.5">
                            {items.map(({ key, pct }) => (
                              <li key={key} className="flex items-center gap-2 font-semibold">
                                <Chapa club={club} text={String(pct)} size={30} />
                                {metrics[key]!.label}
                              </li>
                            ))}
                          </ul>
                        </dd>
                      </div>
                    ) : null,
                  )}
                </dl>
                <p className="mt-2.5 text-sm text-chalk-2">
                  En la chapa, su percentil entre los {meta.positions[latest.pos].toLowerCase()} de las
                  cinco ligas en la {seasonLabel(latest.season)}.
                </p>
              </div>
            )}
            <Link
              href={`/comparador/?j=${player.id}`}
              className="mt-7 inline-flex h-11 items-center rounded-md bg-pop px-5 font-semibold text-pop-ink hover:brightness-105"
            >
              Comparar con otro
            </Link>
          </div>
        </div>
      </div>

      <div className="shell mt-12 space-y-16">
        <SeasonPanel seasons={seasons} metricKeys={referenceSeason.metrics} metrics={metrics} clubs={clubs} leagues={leagues} />

        {player.value_history.length > 1 && (
          <section aria-labelledby="valor">
            <h2 id="valor" className="wide mb-4 text-3xl">Valor de mercado</h2>
            <ValueChart history={player.value_history} club={club} />
            <details className="mt-3">
              <summary className="w-fit rounded-sm font-medium underline decoration-data decoration-2 underline-offset-4">
                Ver todo su historial de mercado
              </summary>
              <table className="nums mt-3">
                <tbody>
                  {player.value_history.toReversed().map(([day, value]) => (
                    <tr key={day} className="border-b border-line">
                      <th scope="row" className="py-1.5 pr-10 text-left font-normal text-ink-2">{formatDate(day)}</th>
                      <td className="text-right font-medium">{formatValue(value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </section>
        )}

        <section aria-labelledby="trayectoria">
          <h2 id="trayectoria" className="wide mb-4 text-3xl">Trayectoria</h2>
          <div className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
            <table className="nums w-full min-w-[40rem]">
              <thead className="narrow text-ink-2">
                <tr className="border-b-2 border-ink [&>th]:px-2 [&>th]:pb-2 [&>th]:font-medium">
                  <th scope="col" className="text-left">Temporada</th>
                  <th scope="col" className="text-left">Equipo</th>
                  {["Edad", "Partidos", "Minutos", "Goles", "Asistencias", "Valor al final"].map((h) => (
                    <th key={h} scope="col" className="text-right">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {seasons.map((s) => (
                  <tr key={s.season} className="border-b border-line [&>td]:px-2 [&>td]:text-right">
                    <th scope="row" className="px-2 py-2 text-left font-medium">{seasonLabel(s.season)}</th>
                    <td>
                      <span className="flex flex-wrap items-center gap-x-4 gap-y-1">
                        {s.clubs.map((id) => (
                          <span key={id} className="flex items-center gap-2 whitespace-nowrap">
                            <Chapa club={meta.clubs[id]!} size={26} />
                            {meta.clubs[id]!.name}
                          </span>
                        ))}
                      </span>
                    </td>
                    <td>{s.age ?? "–"}</td>
                    <td>{formatInt(s.matches)}</td>
                    <td>{formatInt(s.minutes)}</td>
                    <td>{formatInt(s.goals)}</td>
                    <td>{formatInt(s.assists)}</td>
                    <td className="whitespace-nowrap">{formatValue(s.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 text-sm text-ink-2">Solo liga, ni copas ni Europa, y solo en las cinco grandes desde 2017.</p>
        </section>
      </div>
    </>
  );
}
