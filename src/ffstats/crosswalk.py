"""Cruce de identidades entre Understat (vía xGTables) y Transfermarkt.

Cada fuente tiene sus propios ids de partido, club y jugador. En lugar de fiarse
solo de los nombres ("Mbappe-Lottin" frente a "Mbappé"), el cruce usa la
estructura de los datos, de lo más fiable a lo más fino:

1. **Partidos candidatos**: misma liga, temporada y marcador, y fecha a ±1 día.
2. **Clubes**: votación sobre los partidos con un solo candidato. Cada nombre de
   club de Understat se asigna al club de Transfermarkt con el que más coincide.
3. **Partidos definitivos**: con los clubes ya traducidos, (liga, temporada,
   local, visitante) identifica un partido de liga sin ambigüedad.
4. **Jugadores**: dentro de cada partido y equipo, asignación óptima (algoritmo
   húngaro) con una puntuación que combina nombre, minutos y goles/asistencias.
   Después se vota a lo largo de todos los partidos: el id de Transfermarkt con
   el que un jugador coincide en la mayoría de partidos es su pareja, y la
   proporción de votos es la confianza del cruce.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl
from rapidfuzz import fuzz
from rapidfuzz.process import cdist
from scipy.optimize import linear_sum_assignment

from ffstats.config import load_leagues
from ffstats.paths import silver_dir

# Pesos de la puntuación jugador-jugador dentro de un partido y equipo.
W_NAME, W_MINUTES, W_EVENTS = 0.6, 0.3, 0.1
MIN_PAIR_SCORE = 0.55  # por debajo, la pareja de un partido no cuenta como voto
MIN_CONFIDENCE = 0.8  # proporción mínima de votos para dar el cruce por bueno
MIN_GAMES = 3  # con menos partidos, el cruce se marca como "pocos_partidos"
ACCEPTED = ("ok", "pocos_partidos", "duplicado_understat")  # estados que se usan aguas abajo

_TRANSLIT = str.maketrans(
    {"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "ß": "ss", "æ": "ae", "Æ": "AE", "đ": "d",
     "Đ": "D", "\u0131": "i", "œ": "oe", "þ": "th", "ð": "d"}
)  # fmt: skip


def normalize_name(name: str) -> str:
    """'Rasmus Højlund' → 'rasmus hojlund'; 'Mbappe-Lottin' → 'mbappe lottin'."""
    s = unicodedata.normalize("NFKD", name.translate(_TRANSLIT))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


@dataclass
class Crosswalk:
    clubs: pl.DataFrame
    games: pl.DataFrame
    players: pl.DataFrame


# ---------------------------------------------------------------------------
# 1-3. Partidos y clubes
# ---------------------------------------------------------------------------


def prepare_understat_fixtures(fixtures: pl.DataFrame, slug_to_tm: dict[str, str]) -> pl.DataFrame:
    score = pl.col("score").str.split("-")
    return fixtures.filter(
        pl.col("competition").is_in(list(slug_to_tm)) & pl.col("score").is_not_null()
    ).select(
        "fixture_id",
        pl.col("competition").replace_strict(slug_to_tm).alias("competition_id"),
        "season",
        pl.col("date").cast(pl.Utf8).str.slice(0, 10).str.to_date("%Y-%m-%d"),
        "home",
        "away",
        score.list.get(0).cast(pl.Int64).alias("home_goals"),
        score.list.get(1).cast(pl.Int64).alias("away_goals"),
    )


def prepare_tm_games(games: pl.DataFrame, competition_ids: list[str]) -> pl.DataFrame:
    return games.filter(pl.col("competition_id").is_in(competition_ids)).select(
        "game_id",
        "competition_id",
        "season",
        pl.col("date").cast(pl.Date),
        "home_club_id",
        "away_club_id",
        pl.col("home_club_goals").alias("home_goals"),
        pl.col("away_club_goals").alias("away_goals"),
    )


def match_clubs(u_fix: pl.DataFrame, tm_games: pl.DataFrame) -> pl.DataFrame:
    """Nombre de club de Understat → club_id de Transfermarkt, por votación."""
    cand = u_fix.join(
        tm_games, on=["competition_id", "season", "home_goals", "away_goals"], suffix="_tm"
    ).filter((pl.col("date") - pl.col("date_tm")).dt.total_days().abs() <= 1)
    # Solo partidos sin ambigüedad: un candidato por fixture y un fixture por candidato.
    unique = cand.filter((pl.len().over("fixture_id") == 1) & (pl.len().over("game_id") == 1))
    votes = pl.concat(
        [
            unique.select("competition_id", pl.col("home").alias("name"),
                          pl.col("home_club_id").alias("club_id")),
            unique.select("competition_id", pl.col("away").alias("name"),
                          pl.col("away_club_id").alias("club_id")),
        ]
    )  # fmt: skip
    return (
        votes.group_by("competition_id", "name", "club_id")
        .agg(pl.len().alias("votes"))
        .with_columns(
            (pl.col("votes") / pl.col("votes").sum().over("competition_id", "name")).alias(
                "confidence"
            )
        )
        .sort("votes", descending=True)
        .unique(["competition_id", "name"], keep="first")
        .sort("competition_id", "name")
    )


def match_games(u_fix: pl.DataFrame, tm_games: pl.DataFrame, clubs: pl.DataFrame) -> pl.DataFrame:
    club_lookup = clubs.select("competition_id", "name", "club_id")
    keyed = u_fix.join(
        club_lookup.rename({"name": "home", "club_id": "home_club_id"}),
        on=["competition_id", "home"],
    ).join(
        club_lookup.rename({"name": "away", "club_id": "away_club_id"}),
        on=["competition_id", "away"],
    )
    return keyed.join(
        tm_games.drop("home_goals", "away_goals"),
        on=["competition_id", "season", "home_club_id", "away_club_id"],
        suffix="_tm",
    ).select(
        "fixture_id",
        "game_id",
        "competition_id",
        "season",
        "home_club_id",
        "away_club_id",
        (pl.col("date") - pl.col("date_tm")).dt.total_days().alias("date_diff_days"),
    )


# ---------------------------------------------------------------------------
# 4. Jugadores
# ---------------------------------------------------------------------------


def score_matrix(u: dict[str, np.ndarray], t: dict[str, np.ndarray]) -> np.ndarray:
    """Puntuación [0, 1] de cada pareja (jugador Understat, jugador Transfermarkt)."""
    name = cdist(u["name"], t["name"], scorer=fuzz.token_set_ratio) / 100
    minutes = 1 - np.minimum(np.abs(u["minutes"][:, None] - t["minutes"][None, :]), 90) / 90
    events = (u["goals"][:, None] == t["goals"][None, :]) & (
        u["assists"][:, None] == t["assists"][None, :]
    )
    return W_NAME * name + W_MINUTES * minutes + W_EVENTS * events


def assign_group(
    u: dict[str, np.ndarray], t: dict[str, np.ndarray]
) -> list[tuple[int, int, float]]:
    """Asignación óptima uno a uno dentro de un partido y equipo."""
    score = score_matrix(u, t)
    rows, cols = linear_sum_assignment(-score)
    return [
        (int(u["id"][r]), int(t["id"][c]), float(score[r, c]))
        for r, c in zip(rows, cols, strict=True)
        if score[r, c] >= MIN_PAIR_SCORE
    ]


def _with_normalized_names(df: pl.DataFrame) -> pl.DataFrame:
    """Añade name_norm normalizando cada nombre distinto una sola vez."""
    names = df["name"].unique().to_list()
    lookup = pl.DataFrame({"name": names, "name_norm": [normalize_name(n) for n in names]})
    return df.join(lookup, on="name")


def _as_arrays(df: pl.DataFrame) -> dict[str, np.ndarray]:
    return {
        "id": df["player_id"].to_numpy(),
        "name": df["name_norm"].to_list(),
        "minutes": df["minutes"].clip(upper_bound=90).to_numpy(),
        "goals": df["goals"].to_numpy(),
        "assists": df["assists"].to_numpy(),
    }


def match_players(
    u_apps: pl.DataFrame, tm_apps: pl.DataFrame, games: pl.DataFrame
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Devuelve (votos por partido, cruce final por jugador)."""
    sides = games.select("fixture_id", "game_id", "season", "home_club_id", "away_club_id")
    u = (
        u_apps.join(sides, on="fixture_id")
        .with_columns(
            pl.when(pl.col("side") == "h")
            .then(pl.col("home_club_id"))
            .otherwise(pl.col("away_club_id"))
            .alias("club_id")
        )
        .select("game_id", "season", "club_id", "player_id", pl.col("player").alias("name"),
                "minutes", "goals", "assists")
    )  # fmt: skip
    t = tm_apps.join(sides.select("game_id"), on="game_id").select(
        "game_id",
        pl.col("player_club_id").alias("club_id"),
        "player_id",
        pl.col("player_name").alias("name"),
        pl.col("minutes_played").alias("minutes"),
        "goals",
        "assists",
    )
    u, t = _with_normalized_names(u), _with_normalized_names(t)

    t_groups = t.partition_by(["game_id", "club_id"], as_dict=True)
    pairs = []
    for key, ug in u.partition_by(["game_id", "club_id"], as_dict=True).items():
        tg = t_groups.get(key)
        if tg is None:
            continue
        season = ug["season"][0]
        for u_id, t_id, s in assign_group(_as_arrays(ug), _as_arrays(tg)):
            pairs.append((key[0], season, u_id, t_id, s))

    votes = pl.DataFrame(
        pairs,
        schema={"game_id": pl.Int64, "season": pl.Int64, "understat_id": pl.Int64,
                "tm_id": pl.Int64, "score": pl.Float64},
        orient="row",
    )  # fmt: skip
    return votes, summarize_votes(votes, u, t)


def summarize_votes(votes: pl.DataFrame, u: pl.DataFrame, t: pl.DataFrame) -> pl.DataFrame:
    per_pair = votes.group_by("understat_id", "tm_id").agg(
        pl.len().alias("votes"), pl.col("score").mean().alias("mean_score")
    )
    ranked = per_pair.with_columns(
        pl.col("votes").sum().over("understat_id").alias("total_votes"),
        pl.col("votes").rank("ordinal", descending=True).over("understat_id").alias("rank"),
    )
    best = ranked.filter(pl.col("rank") == 1).drop("rank")
    u_names = u.group_by("player_id").agg(pl.col("name").mode().first().alias("understat_name"))
    t_names = t.group_by("player_id").agg(pl.col("name").mode().first().alias("tm_name"))
    out = (
        best.with_columns((pl.col("votes") / pl.col("total_votes")).alias("confidence"))
        .join(u_names, left_on="understat_id", right_on="player_id", how="left")
        .join(t_names, left_on="tm_id", right_on="player_id", how="left")
    )
    # Varios ids de Understat apuntando al mismo jugador de Transfermarkt:
    # - si nunca coinciden en un mismo partido, son la misma persona duplicada
    #   en Understat (pasa con algunos jugadores que cambian de club);
    # - si coinciden en algún partido, son personas distintas: conflicto real.
    out = out.with_columns((pl.len().over("tm_id") > 1).alias("shared_tm_id"))
    shared = out.filter("shared_tm_id").select("understat_id", "tm_id")
    clashing_tm_ids = (
        u.select("game_id", "player_id")
        .join(shared, left_on="player_id", right_on="understat_id")
        .group_by("tm_id", "game_id")
        .agg(pl.col("player_id").n_unique().alias("n"))
        .filter(pl.col("n") > 1)["tm_id"]
        .unique()
    )
    return (
        out.with_columns(
            pl.when(pl.col("shared_tm_id") & pl.col("tm_id").is_in(clashing_tm_ids.implode()))
            .then(pl.lit("conflicto"))
            .when(pl.col("confidence") < MIN_CONFIDENCE)
            .then(pl.lit("dudoso"))
            .when(pl.col("shared_tm_id"))
            .then(pl.lit("duplicado_understat"))
            .when(pl.col("votes") < MIN_GAMES)
            .then(pl.lit("pocos_partidos"))
            .otherwise(pl.lit("ok"))
            .alias("status")
        )
        .with_columns(
            pl.col("status").is_in(ACCEPTED).alias("accepted"),
        )
        .sort("understat_id")
    )


# ---------------------------------------------------------------------------
# Orquestación
# ---------------------------------------------------------------------------


def build(silver: Path | None = None, out_dir: Path | None = None) -> Crosswalk:
    silver = silver or silver_dir("xgtables").parent
    out_dir = out_dir or silver_dir("crosswalk")
    out_dir.mkdir(parents=True, exist_ok=True)
    slug_to_tm = {lg.xgtables: lg.transfermarkt for lg in load_leagues() if lg.xgtables}

    u_fix = prepare_understat_fixtures(
        pl.read_parquet(silver / "xgtables/understat_fixtures.parquet"), slug_to_tm
    )
    tm_games = prepare_tm_games(
        pl.read_parquet(silver / "transfermarkt/games.parquet"), list(slug_to_tm.values())
    )
    clubs = match_clubs(u_fix, tm_games)
    games = match_games(u_fix, tm_games, clubs)
    votes, players = match_players(
        pl.read_parquet(silver / "xgtables/understat_appearances.parquet"),
        pl.read_parquet(silver / "transfermarkt/appearances.parquet"),
        games,
    )
    for name, df in (
        ("clubs", clubs),
        ("games", games),
        ("player_votes", votes),
        ("players", players),
    ):
        df.write_parquet(out_dir / f"{name}.parquet")  # fmt: skip
    review = players.filter(~pl.col("accepted"))
    review.write_csv(out_dir / "revisar_jugadores.csv")

    print(f"  Clubes: {clubs.height} · partidos: {games.height:,} de {u_fix.height:,}")
    for row in players.group_by("status").agg(pl.len()).sort("len", descending=True).iter_rows():
        print(f"  Jugadores {row[0]}: {row[1]:,}")
    print(f"  Para revisar a mano: {review.height} → {out_dir / 'revisar_jugadores.csv'}")
    return Crosswalk(clubs=clubs, games=games, players=players)
