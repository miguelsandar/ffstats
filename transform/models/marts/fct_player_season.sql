-- Grano: jugador × temporada × liga × club. Si un jugador cambia de club en invierno
-- dentro de la misma liga, tiene dos filas.
--
-- Posición de la temporada: el grupo posicional con más minutos como titular y,
-- dentro de él, el puesto concreto con más minutos. Si nunca fue titular, se usa
-- la posición de Transfermarkt (position_source lo indica).
{% set grain = 'player_key, season, league_key, club_id' %}

with matches as (
    select * from {{ ref('fct_player_match') }}
),

starter_minutes as (
    select {{ grain }}, position_group, position_code, sum(minutes) as minutes
    from matches
    where is_starter
    group by all
),

group_minutes as (
    select {{ grain }}, position_group, sum(minutes) as minutes
    from starter_minutes
    group by all
),

primary_group as (
    select
        {{ grain }},
        position_group,
        minutes / sum(minutes) over (partition by {{ grain }})  as position_share
    from group_minutes
    qualify row_number() over (
        partition by {{ grain }} order by minutes desc, position_group
    ) = 1
),

primary_code as (
    select {{ grain }}, position_code
    from starter_minutes
    inner join primary_group using ({{ grain }}, position_group)
    qualify row_number() over (
        partition by {{ grain }} order by starter_minutes.minutes desc, position_code
    ) = 1
),

totals as (
    select
        {{ grain }},
        count(*)                            as matches,
        count(*) filter (where is_starter)  as starts,
        sum(minutes)                        as minutes,
        sum(goals)                          as goals,
        sum(np_goals)                       as np_goals,
        sum(own_goals)                      as own_goals,
        sum(shots)                          as shots,
        sum(np_shots)                       as np_shots,
        sum(penalties_taken)                as penalties_taken,
        sum(penalty_goals)                  as penalty_goals,
        sum(key_passes)                     as key_passes,
        sum(assists)                        as assists,
        sum(xg)                             as xg,
        sum(npxg)                           as npxg,
        sum(xa)                             as xa,
        sum(xg_chain)                       as xg_chain,
        sum(xg_buildup)                     as xg_buildup,
        sum(yellow_cards)                   as yellow_cards,
        sum(red_cards)                      as red_cards,
        min(match_date)                     as first_match_on,
        max(match_date)                     as last_match_on
    from matches
    group by all
)

select
    t.player_key || '@' || cast(t.season as varchar) || '@' || cast(t.club_id as varchar)
                                                    as player_season_key,
    t.*,
    pc.position_code                                as primary_position_code,
    coalesce(pg.position_group, p.tm_position_group) as position_group,
    case
        when pg.position_group is not null then 'understat'
        when p.tm_position_group is not null then 'transfermarkt'
    end                                             as position_source,
    pg.position_share
from totals as t
left join primary_group as pg using ({{ grain }})
left join primary_code as pc using ({{ grain }})
left join {{ ref('dim_player') }} as p using (player_key)
