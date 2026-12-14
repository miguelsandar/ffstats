-- Juntar los clubes de un jugador no puede crear ni perder minutos, goles o partidos.
with clubs as (
    select player_key, season, sum(minutes) as minutes, sum(goals) as goals, sum(matches) as matches
    from {{ ref('fct_player_season') }}
    group by all
)

select *
from {{ ref('agg_player_season') }} as a
full outer join clubs as c using (player_key, season)
where a.minutes is distinct from c.minutes
    or a.goals is distinct from c.goals
    or a.matches is distinct from c.matches
