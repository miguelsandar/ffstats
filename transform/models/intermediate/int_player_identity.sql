-- Una fila por id de jugador de Understat, con la clave de jugador del proyecto.
--
-- player_key = 'tm-<id Transfermarkt>' si el cruce está aceptado; si no, 'us-<id Understat>'.
-- Así, los duplicados de Understat (dos ids para la misma persona) caen en la misma clave.
with understat_players as (
    select
        understat_player_id,
        mode(player_name)   as understat_name,
        min(season)         as first_season,
        max(season)         as last_season
    from {{ ref('stg_understat__appearances') }}
    group by understat_player_id
),

crosswalk as (
    select
        understat_player_id,
        case when accepted then tm_player_id end as tm_player_id,
        status,
        confidence
    from {{ ref('stg_crosswalk__players') }}
)

select
    u.understat_player_id,
    c.tm_player_id,
    coalesce(
        'tm-' || cast(c.tm_player_id as varchar),
        'us-' || cast(u.understat_player_id as varchar)
    )                                   as player_key,
    u.understat_name,
    u.first_season,
    u.last_season,
    coalesce(c.status, 'sin_cruce')     as crosswalk_status,
    c.confidence                        as crosswalk_confidence
from understat_players as u
left join crosswalk as c using (understat_player_id)
