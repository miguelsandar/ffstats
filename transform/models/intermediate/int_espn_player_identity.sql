-- Una fila por jugador de ESPN que ha jugado algún minuto, con la clave de jugador del
-- proyecto: 'tm-<id Transfermarkt>' si el cruce encontró pareja y 'es-<id ESPN>' si no.
with played as (
    select
        espn_player_id,
        min(season)                             as first_season,
        max(season)                             as last_season,
        arg_max(player_name, match_date)        as match_name
    from {{ ref('stg_espn__player_matches') }}
    where minutes > 0
    group by espn_player_id
),

roster as (
    select
        espn_player_id,
        arg_max(player_name, snapshot_date)     as roster_name,
        arg_max(date_of_birth, snapshot_date)   as date_of_birth,
        arg_max(citizenship, snapshot_date)     as citizenship
    from {{ ref('stg_espn__players') }}
    group by espn_player_id
)

select
    p.espn_player_id,
    c.tm_player_id,
    coalesce(
        'tm-' || cast(c.tm_player_id as varchar),
        'es-' || cast(p.espn_player_id as varchar)
    )                                           as player_key,
    coalesce(r.roster_name, p.match_name)       as espn_name,
    r.date_of_birth,
    r.citizenship,
    p.first_season,
    p.last_season,
    coalesce(c.method, 'sin_cruce')             as espn_crosswalk_method
from played as p
left join roster as r using (espn_player_id)
left join {{ ref('stg_crosswalk__espn_players') }} as c using (espn_player_id)
