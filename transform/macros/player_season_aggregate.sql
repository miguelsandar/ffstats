{#
  CTEs que agregan int_player_match_all al grano pedido (jugador × temporada, con o sin
  liga y club): los totales y la posición de la temporada. Lo usan fct_player_season
  (por club) y agg_player_season (todos los clubes juntos).

  Posición de la temporada: el grupo posicional con más minutos como titular y, dentro
  de él, el puesto concreto con más minutos. Si nunca fue titular no sale en primary_group.
#}
{% macro player_season_ctes(grain) %}
matches as (
    select * from {{ ref('int_player_match_all') }}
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
        any_value(stats_source)             as stats_source,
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
        sum(shots_on_target)                as shots_on_target,
        sum(fouls_committed)                as fouls_committed,
        sum(fouls_suffered)                 as fouls_suffered,
        sum(offsides)                       as offsides,
        sum(saves)                          as saves,
        sum(goals_conceded)                 as goals_conceded,
        sum(keeper_saves)                   as keeper_saves,
        sum(keeper_sot_faced)               as keeper_sot_faced,
        sum(keeper_npxg_faced)              as keeper_npxg_faced,
        sum(keeper_np_goals_conceded)       as keeper_np_goals_conceded,
        min(match_date)                     as first_match_on,
        max(match_date)                     as last_match_on
    from matches
    group by all
)
{% endmacro %}
