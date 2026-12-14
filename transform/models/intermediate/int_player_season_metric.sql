-- Jugador × temporada × métrica: exposición (minutos, tiros…) y valor (scale · numerador)
-- totales y en cada mitad de sus partidos (alternos por fecha: 1.º, 3.º, 5.º… y 2.º, 4.º…).
-- Lo que se repite entre las dos mitades es habilidad y lo que no, ruido: de ahí sale la
-- contracción de metric_credibility.
{{ config(materialized='table') }}

with matches as (
    select
        stats_source, player_key, season,
        row_number() over (partition by player_key, season order by match_date, club_id) % 2
                            as half,
        -- exposiciones posibles (columna exposure del seed metrics)
        minutes             as e_minutes,
        np_shots            as e_np_shots,
        keeper_sot_faced    as e_keeper_sot_faced,
        -- numeradores posibles (columna numerator del seed metrics)
        np_goals::double    as np_goals,
        goals::double       as goals,
        np_shots::double    as np_shots,
        shots::double       as shots,
        shots_on_target::double         as shots_on_target,
        npxg::double        as npxg,
        np_goals - npxg     as np_goals_minus_npxg,
        assists::double     as assists,
        xa::double          as xa,
        npxg + xa           as npxg_xa,
        key_passes::double  as key_passes,
        xg_chain::double    as xg_chain,
        xg_buildup::double  as xg_buildup,
        yellow_cards::double            as yellow_cards,
        fouls_committed::double         as fouls_committed,
        fouls_suffered::double          as fouls_suffered,
        keeper_npxg_faced - keeper_np_goals_conceded as keeper_goals_prevented,
        keeper_saves::double            as keeper_saves
    from {{ ref('int_player_match_all') }}
),

long as (
    unpivot matches
    on columns(* exclude (stats_source, player_key, season, half, e_minutes, e_np_shots, e_keeper_sot_faced))
    into name numerator value numerator_value
),

observations as (
    select
        l.stats_source,
        l.player_key,
        l.season,
        l.half,
        m.metric_key,
        m.scope,
        case m.exposure
            when 'minutes' then l.e_minutes
            when 'np_shots' then l.e_np_shots
            when 'keeper_sot_faced' then l.e_keeper_sot_faced
        end                                 as exposure,
        m.scale * l.numerator_value         as value
    from long as l
    inner join {{ ref('metrics') }} as m
        on m.numerator = l.numerator and m.source in (l.stats_source, 'ambas')
)

select
    o.stats_source,
    o.player_key,
    o.season,
    s.position_group,
    s.league_key,
    s.minutes                               as season_minutes,
    o.metric_key,
    sum(o.exposure)                         as exposure,
    sum(o.value)                            as value,
    coalesce(sum(o.exposure) filter (where o.half = 1), 0)  as exposure_a,
    coalesce(sum(o.value) filter (where o.half = 1), 0)     as value_a,
    coalesce(sum(o.exposure) filter (where o.half = 0), 0)  as exposure_b,
    coalesce(sum(o.value) filter (where o.half = 0), 0)     as value_b
from observations as o
inner join {{ ref('agg_player_season') }} as s using (player_key, season)
where o.exposure > 0
    and s.position_group is not null
    and case o.scope
        when 'campo' then s.position_group <> 'POR'
        when 'POR' then s.position_group = 'POR'
        else true
    end
group by all
