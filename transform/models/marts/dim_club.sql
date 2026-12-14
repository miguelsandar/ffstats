-- Clubes de Transfermarkt. club_name es el nombre corto de Understat cuando existe
-- ("Barcelona" en vez de "Futbol Club Barcelona"). Se añaden los clubes de la
-- temporada en curso que no están en la tabla de clubes de Transfermarkt (equipos
-- recién ascendidos, como Coventry o Elversberg): solo con su id y su nombre.
with understat_names as (
    select club_id, min(understat_team_name) as short_name
    from {{ ref('stg_crosswalk__clubs') }}
    group by club_id
),

tm_clubs as (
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
),

espn_only as (
    select
        e.club_id,
        e.espn_team_name                            as club_name,
        e.club_name                                 as club_full_name,
        null::varchar                               as club_code,
        e.league_key                                as domestic_league_key,
        l.tm_competition_id                         as domestic_competition_id,
        null::varchar                               as stadium_name,
        null::bigint                                as stadium_seats,
        null::varchar                               as tm_url
    from {{ ref('stg_crosswalk__espn_clubs') }} as e
    left join {{ ref('stg_config__leagues') }} as l using (league_key)
    where e.club_id not in (select club_id from tm_clubs)
)

select * from tm_clubs
union all by name
select * from espn_only
