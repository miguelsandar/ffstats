"""Validación objetiva de la contracción bayesiana (docs/metodologia.md, sección 2).

Dos pruebas sobre los datos de gold, independientes del SQL que los calcula:

1. **Doble implementación**: κ se vuelve a estimar aquí con NumPy y tiene que coincidir
   con la tabla ``metric_credibility`` que calcula dbt.
2. **Predicción fuera de muestra**: κ se estima solo con temporadas hasta ``TRAIN_UNTIL`` y
   se usa la tasa de cada jugador en la temporada s para predecir la de s+1, en temporadas
   que no han intervenido en la estimación. La tasa contraída debe fallar menos que la
   tasa bruta y que la media de la posición.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb
import numpy as np
import polars as pl

from ffstats.paths import gold_db

TRAIN_UNTIL = 2022  # κ se estima con 2017/18 a 2022/23…
TEST_SEASONS = (2023, 2024)  # …y se prueba prediciendo 2024/25 y 2025/26
MIN_MINUTES = 450  # los jugadores que salen en la web
KAPPA_TOLERANCE = 1e-6

GROUP = ["position_group", "metric_key"]


def split_half_kappa(
    exposure_a: np.ndarray,
    value_a: np.ndarray,
    exposure_b: np.ndarray,
    value_b: np.ndarray,
    group_mean: np.ndarray,
) -> float:
    """κ = ruido / habilidad, a partir de las dos mitades de cada temporada de jugador.

    La habilidad es lo que se repite entre las mitades (su covarianza) y el ruido, lo que
    no. Devuelve ``inf`` si no hay diferencias que se repitan: todo es ruido.
    """
    ok = (exposure_a > 0) & (exposure_b > 0)
    ea, eb = exposure_a[ok], exposure_b[ok]
    total = ea + eb
    half_weight = ea * eb / total
    dev_a = value_a[ok] / ea - group_mean[ok]
    dev_b = value_b[ok] / eb - group_mean[ok]
    skill = np.sum(half_weight * dev_a * dev_b) / np.sum(half_weight)
    noise = np.sum(total * half_weight * (dev_a - dev_b) ** 2) / np.sum(total)
    return float(noise / skill) if skill > 0 else float("inf")


def shrink(value: np.ndarray, exposure: np.ndarray, mean: np.ndarray, kappa: float) -> np.ndarray:
    """Tasa contraída: la propia y la media de la posición, según la exposición."""
    if np.isinf(kappa):
        return mean.astype(float)
    return (value + kappa * mean) / (exposure + kappa)


@dataclass(frozen=True)
class Errors:
    """Error cuadrático medio (ponderado por exposición) al predecir la temporada siguiente."""

    raw: float
    mean: float
    shrunk: float
    pairs: int


def prediction_errors(pairs: pl.DataFrame, kappa: float) -> Errors:
    """``pairs``: una fila por jugador con su temporada s y la siguiente (sufijo ``_next``).

    Se predice la diferencia con la media de la posición, para no mezclar los cambios de
    nivel de toda la liga de una temporada a otra.
    """
    value, exposure, mean, target, weight = (
        pairs[c].to_numpy() for c in ("value", "exposure", "group_mean", "target", "weight")
    )

    def error(prediction: np.ndarray) -> float:
        return float(np.sum(weight * (prediction - mean - target) ** 2) / np.sum(weight))

    return Errors(
        raw=error(value / exposure),
        mean=error(mean),
        shrunk=error(shrink(value, exposure, mean, kappa)),
        pairs=pairs.height,
    )


def load_player_metrics(con: duckdb.DuckDBPyConnection) -> pl.DataFrame:
    columns = (
        "stats_source, player_key, season, position_group, metric_key, season_minutes, "
        "exposure, value, exposure_a, value_a, exposure_b, value_b"
    )
    rows = con.execute(f"select {columns} from intermediate.int_player_season_metric").fetchnumpy()
    df = pl.DataFrame({k: np.asarray(v) for k, v in rows.items()}, strict=False)
    cell = ["stats_source", "season", *GROUP]
    return df.with_columns(
        (pl.col("value").sum().over(cell) / pl.col("exposure").sum().over(cell)).alias("group_mean")
    )


def kappas(df: pl.DataFrame) -> dict[tuple[str, str], float]:
    """κ de cada (posición, métrica) de una fuente."""
    cols = ("exposure_a", "value_a", "exposure_b", "value_b", "group_mean")
    return {
        key: split_half_kappa(*(part[c].to_numpy() for c in cols))
        for key, part in df.partition_by(GROUP, as_dict=True).items()
    }


def check_double_implementation(con: duckdb.DuckDBPyConnection, df: pl.DataFrame) -> int:
    """Compara κ de NumPy y de dbt. Devuelve cuántos se han comparado."""
    checked = 0
    for source in df["stats_source"].unique():
        mine = kappas(df.filter(pl.col("stats_source") == source))
        theirs = con.execute(
            "select position_group, metric_key, kappa from gold.metric_credibility "
            "where stats_source = ?",
            [source],
        ).fetchall()
        for group, metric, kappa in theirs:
            expected = float("inf") if kappa is None else kappa
            got = mine[(group, metric)]
            same = got == expected or abs(got / expected - 1) < KAPPA_TOLERANCE
            if not same:
                raise SystemExit(f"κ distinto en {source}/{group}/{metric}: {got} y {expected}")
            checked += 1
    return checked


def out_of_sample(df: pl.DataFrame) -> pl.DataFrame:
    """Error de cada predicción, por métrica y posición, en las temporadas de prueba."""
    us = df.filter(pl.col("stats_source") == "understat")
    trained = kappas(us.filter(pl.col("season") <= TRAIN_UNTIL))
    following = us.select(
        "player_key",
        *GROUP,
        (pl.col("season") - 1).alias("season"),
        (pl.col("value") / pl.col("exposure") - pl.col("group_mean")).alias("target"),
        pl.col("exposure").alias("weight"),
    )
    pairs = us.filter(
        pl.col("season").is_in(TEST_SEASONS), pl.col("season_minutes") >= MIN_MINUTES
    ).join(following, on=["player_key", "season", *GROUP])
    rows = []
    for (group, metric), part in pairs.partition_by(GROUP, as_dict=True).items():
        kappa = trained[(group, metric)]
        e = prediction_errors(part, kappa)
        rows.append(
            {
                "metric_key": metric,
                "position_group": group,
                "pairs": e.pairs,
                "kappa": kappa,
                "vs_raw": 1 - e.shrunk / e.raw,
                "vs_mean": 1 - e.shrunk / e.mean,
            }
        )
    return pl.DataFrame(rows).sort("metric_key", "position_group")


def run() -> None:
    with duckdb.connect(str(gold_db()), read_only=True) as con:
        df = load_player_metrics(con)
        n = check_double_implementation(con, df)
    print(f"  κ calculado dos veces (dbt y NumPy): {n} de {n} coinciden")

    result = out_of_sample(df)
    print(
        f"  Predicción de la temporada siguiente (κ hasta {TRAIN_UNTIL}/{TRAIN_UNTIL - 1999}, "
        f"jugadores con {MIN_MINUTES}+ minutos)\n"
        "  Error que se ahorra la tasa contraída frente a…   la bruta   la media"
    )
    by_metric = result.group_by("metric_key").agg(
        pl.col("vs_raw", "vs_mean").dot(pl.col("pairs")) / pl.col("pairs").sum()
    )
    for row in by_metric.sort("vs_mean", descending=True).iter_rows(named=True):
        print(f"    {row['metric_key']:<46}{row['vs_raw']:>8.1%} {row['vs_mean']:>10.1%}")
    cells = result.height
    print(
        f"  Mejor que la bruta en {result.filter(pl.col('vs_raw') > 0).height} de {cells} casos "
        f"(métrica y posición) y mejor o igual que la media en "
        f"{result.filter(pl.col('vs_mean') >= 0).height} de {cells}"
    )
    if result.select((pl.col("vs_raw") <= 0).any()).item():
        worse = result.filter(pl.col("vs_raw") <= 0).select(GROUP).rows()
        raise SystemExit(f"La tasa contraída predice peor que la bruta en: {worse}")


if __name__ == "__main__":
    run()
