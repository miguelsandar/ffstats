import Link from "next/link";

export default function NotFound() {
  return (
    <div className="shell py-20">
      <h1 className="wide text-4xl md:text-5xl">Fuera de juego</h1>
      <p className="mt-4 max-w-[50ch] text-lg text-ink-2">
        Te has adelantado a la defensa: esta página no existe. Si buscabas a un jugador, puede que
        esta temporada no jugase en las cinco grandes.
      </p>
      <Link
        href="/buscador/"
        className="mt-6 inline-flex h-11 items-center rounded-md bg-pop px-5 font-semibold text-pop-ink"
      >
        Volver al buscador
      </Link>
    </div>
  );
}
