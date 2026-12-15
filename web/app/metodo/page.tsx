import type { Metadata } from "next";
import { meta, referenceSeason } from "@/lib/data.server";
import { share } from "@/lib/site";

export const metadata: Metadata = share(
  "Método",
  "Cómo se calculan las cifras de FFStats: corrección por minutos, percentiles y fiabilidad.",
);

export default function MethodPage() {
  const metrics = referenceSeason.metrics.map((m) => meta.metrics[m]!);
  const categories = [...new Set(metrics.map((m) => m.category))];
  return (
    <div className="shell pt-10">
      <h1 className="wide text-4xl md:text-5xl">Método</h1>
      <div className="mt-8 grid gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,38rem)_1fr]">
        <div className="space-y-10 text-lg [&_h2]:mb-2 [&_h2]:text-2xl [&_h2]:font-bold [&_p+p]:mt-3">
          <section>
            <h2>Todo va por 90 minutos</h2>
            <p>
              Un titular acumula más goles que un suplente solo por jugar más. Por eso cada cifra se
              divide entre los minutos y se multiplica por 90, que es un partido entero.
            </p>
          </section>
          <section>
            <h2>Con pocos minutos, manda la media</h2>
            <p>
              Quien juega dos minutos y marca lleva 45 goles por partido. Ni Haaland. Y no significa nada. La cifra corregida mezcla lo que hizo el jugador con la media de su puesto: con
              pocos minutos pesa más la media, y con muchos pesa más él.
            </p>
            <p>
              Cuántos minutos hacen falta depende de la estadística, y sale de los datos. En un
              delantero, los tiros pesan la mitad con unos 600 minutos, y los goles necesitan unos
              1.850.
            </p>
            <p>
              Lo comprobamos prediciendo la temporada siguiente con años que no se usaron en el
              cálculo: la cifra corregida acierta más que la normal en todas las estadísticas y
              puestos.
            </p>
          </section>
          <section>
            <h2>El percentil compara con los del mismo puesto</h2>
            <p>
              Un 90 significa que supera al 90 % de los que juegan en su puesto. Solo cuentan los
              jugadores con 450 minutos o más. El puesto es donde más minutos jugó esa temporada.
            </p>
          </section>
          <section>
            <h2>La fiabilidad dice cuánto creerse</h2>
            <p>
              Con un 80 %, la cifra es casi toda del jugador. Con un 10 %, es casi toda la media de
              su puesto, y sale atenuada con el aviso “poco fiable”. Les pasa a la puntería
              y a los goles que evita un portero: lo de un año apenas dice nada del siguiente.
            </p>
          </section>
          <section>
            <h2>Lo que no se ve aquí</h2>
            <p>
              Nada está ajustado por equipo: un central del Barcelona toca más jugadas de ataque que
              uno de un recién ascendido. Tampoco hay datos de defensa, como robos o duelos, porque
              la fuente no los da, y no nos los vamos a inventar.
            </p>
          </section>
        </div>
        <section aria-labelledby="glosario">
          <h2 id="glosario" className="mb-4 text-2xl font-bold">Glosario</h2>
          <p className="mb-6 text-ink-2">
            xG son goles esperados: la probabilidad de que un tiro acabe en gol según desde dónde y
            cómo se hace. La n y la p de npxG quitan los penaltis.
          </p>
          {categories.map((category) => (
            <dl key={category} className="border-t border-line py-4">
              {metrics.filter((m) => m.category === category).map((m) => (
                <div key={m.label} className="py-1.5">
                  <dt className="font-semibold">{m.label}</dt>
                  <dd className="text-ink-2">{m.description}.</dd>
                </div>
              ))}
            </dl>
          ))}
        </section>
      </div>
    </div>
  );
}
