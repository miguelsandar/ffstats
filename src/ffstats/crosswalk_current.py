"""Cruce de identidades de la temporada en curso (2026/27).

Para 2017-2026 los jugadores se cruzan partido a partido, porque Understat y
Transfermarkt comparten los partidos. En la temporada en curso no hay partidos en
común: Transfermarkt está congelado desde julio de 2026. Lo que sí identifica a una
persona es su **fecha de nacimiento**, que ESPN y Transfermarkt traen las dos.

1. **Jugadores ESPN ↔ Transfermarkt**: candidatos con la misma fecha de nacimiento,
   puntuados por similitud de nombre. Asignación uno a uno, de mayor a menor
   puntuación (un id de Transfermarkt no puede ser de dos jugadores):
   - misma fecha y similitud ≥ 0,8 → ``fecha_y_nombre``;
   - fecha a ±1 día (zona horaria o errata) y similitud ≥ 0,9 → ``fecha_aprox_y_nombre``.
2. **Clubes ESPN ↔ Transfermarkt**: votación con el club que Transfermarkt asignaba
   (en julio) a los jugadores cruzados. Si el voto no es claro (equipos recién
   ascendidos, cuyos jugadores venían de otros clubes), se decide por nombre entre los
   primeros equipos del directorio de clubes de Transfermarkt (sin filiales ni
   juveniles), desempatando por votos y por cuántas veces aparece cada club.
3. **Pases de respaldo**, ya con los clubes:
   - misma fecha, similitud entre 0,5 y 0,8 y mismo club → ``fecha_nombre_club``;
   - sin fecha en alguna fuente (o fechas del mismo año), similitud ≥ 0,85 y mismo
     club → ``nombre_club``.
4. **Sportmonks ↔ ESPN** (foto de xGTables del 2 de diciembre de 2026): equipos dentro
   de cada liga por nombre y, sobre todo, por plantilla compartida ("Olympique
   Lyonnais" y "Lyon" apenas se parecen, sus jugadores sí); después, jugadores por
   nombre dentro de cada equipo. Las dos asignaciones, con el algoritmo húngaro.

Validación con señales que **no** se usan para cruzar: la nacionalidad (ESPN frente a
Transfermarkt) y, para Sportmonks, los minutos y goles de cada jugador.
"""

from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl
from rapidfuzz import fuzz
from rapidfuzz.process import cdist
from scipy.optimize import linear_sum_assignment

from ffstats.config import load_leagues
from ffstats.crosswalk import normalize_name
from ffstats.paths import silver_dir

STRONG_NAME = 0.8  # con la misma fecha de nacimiento, basta el nombre
NEAR_DATE_NAME = 0.9  # con la fecha a ±1 día, el nombre tiene que ser casi igual
WEAK_NAME = 0.5  # con la misma fecha, nombre a medias: hace falta el club
FALLBACK_NAME = 0.85  # sin fecha de nacimiento: nombre casi igual y mismo club
CLUB_VOTE_SHARE = 0.5  # el voto decide el club si se lo lleva al menos la mitad…
CLUB_MIN_VOTES = 5  # …y con al menos 5 jugadores
CLUB_NAME = 0.9  # similitud mínima de nombre de club cuando decide el nombre
NOT_FIRST_TEAM = re.compile(
    r"\b(u ?\d{2}|sub ?\d{2}|yth|youth|jgd|gio|primavera|reserves?|academy|juniors?|"
    r"ii|iii|b|c|for)\b"
)  # filiales y juveniles: "Barcelona C", "Espanyol U18", "Hamburger SV II"…
SQUAD_NAME = 0.85  # dos jugadores "se llaman igual" al comparar plantillas
MIN_TEAM_SCORE = 0.5  # equipos Sportmonks ↔ ESPN: 0,3·nombre + 0,7·plantilla compartida
MIN_SM_PLAYER = 0.6  # jugadores Sportmonks ↔ ESPN dentro de un equipo


# Mismo país escrito de otra forma (ESPN → Transfermarkt). Solo para validar el cruce.
COUNTRY_ALIASES = {
    "USA": "United States",
    "Ivory Coast": "Cote d'Ivoire",
    "Czechia": "Czech Republic",
    "Bosnia and Herzegovina": "Bosnia-Herzegovina",
    "Congo DR": "DR Congo",
    "South Korea": "Korea, South",
    "Republic of Ireland": "Ireland",
    "Gambia": "The Gambia",
    "Turkiye": "Turkey",
    "Cape Verde": "Cape Verde Islands",
    "North Korea": "Korea, North",
}


def normalize_country(country: str | None) -> str | None:
    if not country:
        return None
    return normalize_name(COUNTRY_ALIASES.get(country, country))


def name_similarity(a: list[str | None], b: str | None) -> float:
    """Máxima similitud (0-1) entre las variantes de nombre de ``a`` y el nombre ``b``."""
    if not b:
        return 0.0
    nb = normalize_name(b)
    return max((fuzz.token_set_ratio(normalize_name(x), nb) / 100 for x in a if x), default=0.0)


def greedy_one_to_one(pairs: pl.DataFrame, left: str, right: str, score: str) -> pl.DataFrame:
    """Elige parejas de mayor a menor puntuación sin repetir ningún id de los dos lados."""
    used_l, used_r, keep = set(), set(), []
    for row in pairs.sort(score, descending=True).iter_rows(named=True):
        if row[left] in used_l or row[right] in used_r:
            continue
        used_l.add(row[left])
        used_r.add(row[right])
        keep.append(row)
    return pl.DataFrame(keep, schema=pairs.schema)


def hungarian(
    names_a: list[str], names_b: list[str | list[str]], min_score: float
) -> list[tuple[int, int, float]]:
    """Asignación óptima uno a uno por nombre. Cada elemento de ``names_b`` puede ser un
    nombre o una lista de variantes (cuenta la que más se parezca).
    Devuelve (índice a, índice b, puntuación)."""
    if not names_a or not names_b:
        return []
    a = [normalize_name(n) for n in names_a]
    variants = [[v] if isinstance(v, str) else v for v in names_b]
    score = np.zeros((len(a), len(variants)))
    for j, vs in enumerate(variants):
        col = cdist(a, [normalize_name(v) for v in vs], scorer=fuzz.token_set_ratio) / 100
        score[:, j] = col.max(axis=1)
    rows, cols = linear_sum_assignment(-score)
    return [
        (int(r), int(c), float(score[r, c]))
        for r, c in zip(rows, cols, strict=True)
        if score[r, c] >= min_score
    ]


# ---------------------------------------------------------------------------
# Entradas
# ---------------------------------------------------------------------------


def espn_people(roster_players: pl.DataFrame, player_matches: pl.DataFrame) -> pl.DataFrame:
    """Un jugador de ESPN por fila: datos de su plantilla más reciente y, si ya no está
    en ninguna plantilla, nombre y equipo de su último partido."""
    latest = (
        roster_players.sort("snapshot_date")
        .group_by("espn_player_id")
        .last()
        .select(
            "espn_player_id", "player_name", "full_name", "date_of_birth", "citizenship",
            "espn_team_id", "league_key",
        )
    )  # fmt: skip
    from_matches = (
        player_matches.sort("match_date")
        .group_by("espn_player_id")
        .last()
        .join(latest.select("espn_player_id"), on="espn_player_id", how="anti")
        .select(
            "espn_player_id",
            "player_name",
            pl.lit(None, pl.String).alias("full_name"),
            pl.lit(None, pl.Date).alias("date_of_birth"),
            pl.lit(None, pl.String).alias("citizenship"),
            "espn_team_id",
            "league_key",
        )
    )
    return pl.concat([latest, from_matches])


def tm_people(tm_players: pl.DataFrame) -> pl.DataFrame:
    return tm_players.select(
        pl.col("player_id").alias("tm_player_id"),
        pl.col("name").alias("tm_name"),
        pl.col("date_of_birth").cast(pl.Date),
        pl.col("country_of_citizenship").alias("tm_citizenship"),
        pl.col("current_club_id").alias("tm_club_id"),
    )


def tm_club_directory(tm_dir: Path) -> pl.DataFrame:
    """Todos los clubes que menciona Transfermarkt (clubes, plantillas, traspasos y
    valoraciones), con su nombre más usado y cuántas veces aparece. Incluye clubes que
    no están en su tabla de clubes, como muchos recién ascendidos."""
    mentions = [
        pl.read_parquet(tm_dir / "clubs.parquet").select("club_id", "name"),
        pl.read_parquet(tm_dir / "players.parquet").select(
            pl.col("current_club_id").alias("club_id"), pl.col("current_club_name").alias("name")
        ),
        pl.read_parquet(tm_dir / "player_valuations.parquet").select(
            pl.col("current_club_id").alias("club_id"), pl.col("current_club_name").alias("name")
        ),
    ]
    transfers = pl.read_parquet(tm_dir / "transfers.parquet")
    for side in ("from", "to"):
        mentions.append(
            transfers.select(
                pl.col(f"{side}_club_id").alias("club_id"),
                pl.col(f"{side}_club_name").alias("name"),
            )
        )
    return (
        pl.concat(mentions)
        .drop_nulls()
        .group_by("club_id", "name")
        .agg(pl.len().alias("n"))
        .group_by("club_id")
        .agg(
            pl.col("name").sort_by("n", descending=True).first().alias("tm_club_name"),
            pl.col("n").sum().alias("mentions"),
        )
    )


def team_name_variants(team: dict) -> list[str]:
    """Nombres de un equipo de ESPN: el visible y el del slug ("esp.deportivo_coruna")."""
    variants = [team["team_name"]]
    if team.get("slug"):
        variants.append(team["slug"].split(".", 1)[-1].replace("_", " "))
    return variants


# ---------------------------------------------------------------------------
# 1-3. ESPN ↔ Transfermarkt
# ---------------------------------------------------------------------------


def _scored(pairs: pl.DataFrame) -> pl.DataFrame:
    sims = [
        name_similarity([r["player_name"], r["full_name"]], r["tm_name"])
        for r in pairs.select("player_name", "full_name", "tm_name").iter_rows(named=True)
    ]
    return pairs.with_columns(pl.Series("name_score", sims, dtype=pl.Float64))


def club_votes(matched: pl.DataFrame, people: pl.DataFrame, tm: pl.DataFrame) -> pl.DataFrame:
    """Votos de cada equipo de ESPN por cada club de Transfermarkt (el club de julio de sus
    jugadores cruzados)."""
    return (
        matched.join(people.select("espn_player_id", "espn_team_id"), on="espn_player_id")
        .join(tm.select("tm_player_id", "tm_club_id"), on="tm_player_id")
        .drop_nulls("tm_club_id")
        .group_by("espn_team_id", "tm_club_id")
        .agg(pl.len().alias("votes"))
        .with_columns(
            (pl.col("votes") / pl.col("votes").sum().over("espn_team_id")).alias("vote_share")
        )
    )


def match_clubs(votes: pl.DataFrame, teams: pl.DataFrame, directory: pl.DataFrame) -> pl.DataFrame:
    """Club de Transfermarkt de cada equipo de ESPN: por voto si es claro y, si no, por
    nombre entre los primeros equipos (desempate: votos y apariciones)."""
    first_teams = directory.filter(
        ~pl.col("tm_club_name")
        .map_elements(normalize_name, return_dtype=pl.String)
        .str.contains(NOT_FIRST_TEAM.pattern)
    )
    dir_names = [normalize_name(n) for n in first_teams["tm_club_name"]]
    rows = []
    for team in teams.iter_rows(named=True):
        tv = votes.filter(pl.col("espn_team_id") == team["espn_team_id"]).sort(
            "votes", descending=True
        )
        top = tv.row(0, named=True) if tv.height else None
        if top and top["vote_share"] >= CLUB_VOTE_SHARE and top["votes"] >= CLUB_MIN_VOTES:
            choice, method = top["tm_club_id"], "votos"
        else:
            variants = [normalize_name(v) for v in team_name_variants(team)]
            score = sum(cdist([v], dir_names, scorer=fuzz.token_set_ratio)[0] for v in variants)
            cands = first_teams.with_columns(
                pl.Series("name_score", score / (100 * len(variants)))
            ).filter(pl.col("name_score") >= CLUB_NAME)
            cands = cands.join(
                tv.select("tm_club_id", "votes").rename({"tm_club_id": "club_id"}),
                on="club_id",
                how="left",
            ).with_columns(pl.col("votes").fill_null(0))
            if cands.height:
                best = cands.sort(["votes", "mentions", "name_score"], descending=True).row(
                    0, named=True
                )
                choice, method = best["club_id"], "nombre"
            elif top:
                choice, method = top["tm_club_id"], "votos_debil"
            else:
                choice, method = None, "sin_cruce"
        chosen = tv.filter(pl.col("tm_club_id") == choice)
        rows.append(
            {
                "espn_team_id": team["espn_team_id"],
                "team_name": team["team_name"],
                "league_key": team["league_key"],
                "tm_club_id": choice,
                "method": method,
                "votes": chosen["votes"][0] if chosen.height else 0,
                "vote_share": chosen["vote_share"][0] if chosen.height else 0.0,
            }
        )
    clubs = pl.DataFrame(rows).join(
        directory.rename({"club_id": "tm_club_id"}).select("tm_club_id", "tm_club_name"),
        on="tm_club_id",
        how="left",
    )
    repeated = clubs.filter(
        pl.col("tm_club_id").is_duplicated() & pl.col("tm_club_id").is_not_null()
    )
    if repeated.height:
        raise ValueError(f"Dos equipos de ESPN con el mismo club de Transfermarkt:\n{repeated}")
    return clubs.sort("espn_team_id")


def _date_candidates(people: pl.DataFrame, tm: pl.DataFrame) -> pl.DataFrame:
    """Parejas con la misma fecha de nacimiento o a ±1 día (``day_diff``)."""
    known = people.drop_nulls("date_of_birth")
    tm_known = tm.drop_nulls("date_of_birth")
    parts = []
    for diff in (0, -1, 1):
        shifted = known.with_columns(
            (pl.col("date_of_birth") + timedelta(days=diff)).alias("date_of_birth"),
            pl.lit(diff).alias("day_diff"),
        )
        parts.append(shifted.join(tm_known, on="date_of_birth"))
    return _scored(pl.concat(parts))


def match_espn_tm(
    people: pl.DataFrame, tm: pl.DataFrame, teams: pl.DataFrame, directory: pl.DataFrame
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Devuelve (cruce de jugadores ESPN → Transfermarkt, cruce de equipos ESPN → club)."""
    candidates = _date_candidates(people, tm)
    cols = ["espn_player_id", "tm_player_id", "name_score"]

    # 1. Fecha y nombre claro (la fecha exacta va antes que la aproximada)
    strong = candidates.filter(
        ((pl.col("day_diff") == 0) & (pl.col("name_score") >= STRONG_NAME))
        | ((pl.col("day_diff") != 0) & (pl.col("name_score") >= NEAR_DATE_NAME))
    ).with_columns((pl.col("name_score") + (pl.col("day_diff") == 0)).alias("rank"))
    strong = greedy_one_to_one(
        strong.select(*cols, "day_diff", "rank"), "espn_player_id", "tm_player_id", "rank"
    )
    strong = strong.select(
        *cols,
        pl.when(pl.col("day_diff") == 0)
        .then(pl.lit("fecha_y_nombre"))
        .otherwise(pl.lit("fecha_aprox_y_nombre"))
        .alias("method"),
    )

    # 2. Clubes: voto claro o, si no, nombre
    clubs = match_clubs(club_votes(strong, people, tm), teams, directory)
    club_of_team = people.select("espn_player_id", "espn_team_id").join(
        clubs.select("espn_team_id", pl.col("tm_club_id").alias("mapped_club_id")),
        on="espn_team_id",
    )

    # 3a. Misma fecha, nombre a medias y mismo club
    weak = (
        candidates.filter(
            (pl.col("day_diff") == 0)
            & pl.col("name_score").is_between(WEAK_NAME, STRONG_NAME, closed="left")
        )
        .join(club_of_team, on="espn_player_id")
        .filter(pl.col("tm_club_id") == pl.col("mapped_club_id"))
        .join(strong, on="espn_player_id", how="anti")
        .join(strong, on="tm_player_id", how="anti")
        .select(cols)
    )
    weak = greedy_one_to_one(weak, "espn_player_id", "tm_player_id", "name_score").with_columns(
        pl.lit("fecha_nombre_club").alias("method")
    )
    matched = pl.concat([strong, weak])

    # 3b. Nombre casi igual en el mismo club, si falta la fecha en alguna fuente
    #     o las dos fechas son del mismo año (posible errata)
    rest = people.join(matched, on="espn_player_id", how="anti").join(
        club_of_team, on="espn_player_id"
    )
    free_tm = tm.join(matched, on="tm_player_id", how="anti")
    fallback = _scored(
        rest.join(free_tm, left_on="mapped_club_id", right_on="tm_club_id", suffix="_tm").filter(
            pl.col("date_of_birth").is_null()
            | pl.col("date_of_birth_tm").is_null()
            | (pl.col("date_of_birth").dt.year() == pl.col("date_of_birth_tm").dt.year())
        )
    ).filter(pl.col("name_score") >= FALLBACK_NAME)
    fallback = greedy_one_to_one(
        fallback.select(cols), "espn_player_id", "tm_player_id", "name_score"
    ).with_columns(pl.lit("nombre_club").alias("method"))
    matched = pl.concat([matched, fallback])

    players = (
        people.join(matched, on="espn_player_id", how="left")
        .join(tm.select("tm_player_id", "tm_name", "tm_citizenship"), on="tm_player_id", how="left")
        .with_columns(
            pl.col("method").fill_null("sin_cruce"),
            (
                pl.col("citizenship").map_elements(normalize_country, return_dtype=pl.String)
                == pl.col("tm_citizenship").map_elements(normalize_country, return_dtype=pl.String)
            ).alias("same_citizenship"),
        )
        .select(
            "espn_player_id", "tm_player_id", "method", "name_score", "player_name", "tm_name",
            "espn_team_id", "league_key", "same_citizenship",
        )
        .sort("espn_player_id")
    )  # fmt: skip
    return players, clubs


# ---------------------------------------------------------------------------
# 4. Sportmonks ↔ ESPN
# ---------------------------------------------------------------------------


def espn_squads(people: pl.DataFrame, player_matches: pl.DataFrame) -> pl.DataFrame:
    """Cada equipo de ESPN con todos los jugadores que han pasado por él: los de su
    plantilla actual y los que jugaron algún partido con él (traspasos y cesiones)."""
    cols = ["espn_player_id", "player_name", "espn_team_id", "league_key"]
    return pl.concat([people.select(cols), player_matches.select(cols)]).unique(
        ["espn_player_id", "espn_team_id"], keep="first"
    )


def match_sportmonks(
    sm_players: pl.DataFrame, espn_teams: pl.DataFrame, squads: pl.DataFrame
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Devuelve (cruce de jugadores Sportmonks → ESPN, cruce de equipos Sportmonks → ESPN).

    Un jugador que cambió de club sale en Sportmonks una vez por club; en ``squads``
    está en todos los equipos de ESPN por los que pasó. Las parejas de cada club se
    juntan y se vuelve a asignar uno a uno por jugador."""
    slug_to_key = {lg.xgtables: lg.key for lg in load_leagues() if lg.xgtables}
    sm = sm_players.with_columns(
        pl.col("competition").replace_strict(slug_to_key).alias("league_key")
    )
    teams = espn_teams.unique("espn_team_id")

    # Equipos: nombre (30 %) y, sobre todo, parecido de plantillas (70 %): qué parte de
    # los jugadores del club de Sportmonks tiene un nombre equivalente en el equipo de ESPN.
    club_rows = []
    for league in sorted(sm["league_key"].unique()):
        sm_lg = sm.filter(pl.col("league_key") == league).unique(["club_id", "player_id"])
        sm_clubs = sm_lg.unique("club_id").sort("club_id")
        es_teams = teams.filter(pl.col("league_key") == league).sort("espn_team_id")
        es_lg = squads.filter(pl.col("league_key") == league)
        same_name = (
            cdist(
                [normalize_name(n) for n in sm_lg["player"]],
                [normalize_name(n) for n in es_lg["player_name"]],
                scorer=fuzz.token_set_ratio,
                workers=-1,
            )
            >= SQUAD_NAME * 100
        )
        overlap = np.zeros((sm_clubs.height, es_teams.height))
        sm_club_idx = {c: i for i, c in enumerate(sm_clubs["club_id"])}
        es_team_idx = {t: j for j, t in enumerate(es_teams["espn_team_id"])}
        es_cols = np.array([es_team_idx.get(t, -1) for t in es_lg["espn_team_id"]])
        for r, club in enumerate(sm_lg["club_id"]):
            hits = np.unique(es_cols[same_name[r] & (es_cols >= 0)])
            overlap[sm_club_idx[club], hits] += 1
        overlap /= sm_lg.group_by("club_id").len().sort("club_id")["len"].to_numpy()[:, None]
        names = np.zeros_like(overlap)
        for j, t in enumerate(es_teams.iter_rows(named=True)):
            variants = [normalize_name(v) for v in team_name_variants(t)]
            names[:, j] = (
                cdist(
                    [normalize_name(n) for n in sm_clubs["club"]],
                    variants,
                    scorer=fuzz.token_set_ratio,
                ).max(axis=1)
                / 100
            )
        score = 0.3 * names + 0.7 * overlap
        rows, cols = linear_sum_assignment(-score)
        for i, j in zip(rows, cols, strict=True):
            if score[i, j] < MIN_TEAM_SCORE:
                continue
            club_rows.append(
                {
                    "sm_club_id": sm_clubs["club_id"][int(i)],
                    "sm_club_name": sm_clubs["club"][int(i)],
                    "espn_team_id": es_teams["espn_team_id"][int(j)],
                    "espn_team_name": es_teams["team_name"][int(j)],
                    "league_key": league,
                    "name_score": float(names[i, j]),
                    "squad_overlap": float(overlap[i, j]),
                }
            )
    clubs = pl.DataFrame(club_rows)

    player_rows = []
    for club in clubs.iter_rows(named=True):
        a = sm.filter(pl.col("club_id") == club["sm_club_id"]).unique("player_id").sort("player_id")
        b = squads.filter(pl.col("espn_team_id") == club["espn_team_id"]).sort("espn_player_id")
        for i, j, s in hungarian(a["player"].to_list(), b["player_name"].to_list(), MIN_SM_PLAYER):
            player_rows.append(
                {
                    "sm_player_id": a["player_id"][i],
                    "espn_player_id": b["espn_player_id"][j],
                    "sm_name": a["player"][i],
                    "espn_name": b["player_name"][j],
                    "name_score": s,
                }
            )
    pairs = pl.DataFrame(player_rows).unique(["sm_player_id", "espn_player_id"])
    players = greedy_one_to_one(pairs, "sm_player_id", "espn_player_id", "name_score")
    return players.sort("sm_player_id"), clubs


# ---------------------------------------------------------------------------
# Ejecución
# ---------------------------------------------------------------------------


def _pct(x: float) -> str:
    return f"{100 * x:.2f} %"


def build(silver: Path | None = None) -> dict[str, pl.DataFrame]:
    silver = silver or silver_dir("crosswalk").parent
    espn = silver / "espn"
    people = espn_people(
        pl.read_parquet(espn / "players.parquet"), pl.read_parquet(espn / "player_matches.parquet")
    )
    tm = tm_people(pl.read_parquet(silver / "transfermarkt" / "players.parquet"))
    teams = (
        pl.read_parquet(espn / "teams.parquet")
        .sort("snapshot_date")
        .unique("espn_team_id", keep="last")
    )
    directory = tm_club_directory(silver / "transfermarkt")
    players, clubs = match_espn_tm(people, tm, teams, directory)

    out = {"espn_players": players, "espn_clubs": clubs}
    sm_path = silver / "xgtables" / "current_players.parquet"
    if sm_path.exists():
        squads = espn_squads(people, pl.read_parquet(espn / "player_matches.parquet"))
        sm_players, sm_clubs = match_sportmonks(pl.read_parquet(sm_path), teams, squads)
        out |= {"sportmonks_players": sm_players, "sportmonks_clubs": sm_clubs}

    out_dir = silver / "crosswalk"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in out.items():
        df.write_parquet(out_dir / f"{name}.parquet")
    players.filter(pl.col("method") != "fecha_y_nombre").write_csv(
        out_dir / "revisar_jugadores_espn.csv"
    )

    # Resumen ponderado por minutos jugados en la temporada
    minutes = (
        pl.read_parquet(espn / "player_matches.parquet")
        .group_by("espn_player_id")
        .agg(pl.col("minutes").sum())
    )
    summary = players.join(minutes, on="espn_player_id", how="left").with_columns(
        pl.col("minutes").fill_null(0)
    )
    total = summary["minutes"].sum()
    print("  ESPN → Transfermarkt (jugadores, minutos de la temporada):")
    for row in (
        summary.group_by("method")
        .agg(pl.len().alias("n"), pl.col("minutes").sum())
        .sort("n", descending=True)
    ).iter_rows(named=True):
        print(
            f"    {row['method']:<18} {row['n']:>5} jugadores · "
            f"{_pct(row['minutes'] / total)} de los minutos"
        )
    methods = dict(clubs.group_by("method").len().iter_rows())
    print(f"  Clubes ESPN → Transfermarkt: {clubs.height} ({methods})")
    if "sportmonks_players" in out:
        print(
            f"  Sportmonks → ESPN: {out['sportmonks_clubs'].height} equipos, "
            f"{out['sportmonks_players'].height} jugadores"
        )
    return out
