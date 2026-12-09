-- Dimensión de cambio lento de tipo 2 (SCD2): una versión del jugador por cada
-- revisión de Transfermarkt. Cada versión es válida en [valid_from, valid_to);
-- la vigente tiene valid_to = 9999-12-31 e is_current = true.
--
-- Uso típico (consulta "point-in-time"): valor y club de un jugador en una fecha d
--   ... on h.player_key = x.player_key and d >= h.valid_from and d < h.valid_to
with players as (
    select distinct player_key, tm_player_id
    from {{ ref('int_player_identity') }}
    where tm_player_id is not null
),

versions as (
    select
        p.player_key,
        v.tm_player_id,
        v.club_id,
        v.club_name,
        v.competition_id,
        v.market_value_eur,
        v.valued_on                                             as valid_from,
        lead(v.valued_on) over (
            partition by v.tm_player_id order by v.valued_on
        )                                                       as next_valid_from
    from {{ ref('stg_tm__valuations') }} as v
    inner join players as p using (tm_player_id)
)

select
    v.player_key || '@' || strftime(v.valid_from, '%Y-%m-%d')  as player_version_key,
    v.player_key,
    v.tm_player_id,
    v.club_id,
    v.club_name,
    v.competition_id,
    l.league_key,
    v.market_value_eur,
    v.valid_from,
    coalesce(v.next_valid_from, date '9999-12-31')             as valid_to,
    v.next_valid_from is null                                  as is_current
from versions as v
left join {{ ref('stg_config__leagues') }} as l
    on l.tm_competition_id = v.competition_id
