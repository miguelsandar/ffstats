-- Todos los clubes de Transfermarkt. club_name es el nombre corto de Understat
-- cuando existe ("Barcelona" en vez de "Futbol Club Barcelona").
with understat_names as (
    select club_id, min(understat_team_name) as short_name
    from {{ ref('stg_crosswalk__clubs') }}
    group by club_id
)

select
    c.club_id,
    coalesce(u.short_name, c.club_full_name)    as club_name,
    c.club_full_name,
    c.club_code,
    l.league_key                                as domestic_league_key,
    c.domestic_competition_id,
    c.stadium_name,
    c.stadium_seats,
    c.tm_url
from {{ ref('stg_tm__clubs') }} as c
left join understat_names as u using (club_id)
left join {{ ref('stg_config__leagues') }} as l
    on l.tm_competition_id = c.domestic_competition_id
