-- Grano: jugador × temporada × métrica, con todos sus clubes juntos.
--   value_raw     tasa observada (por 90 minutos, o proporción)
--   value_shrunk  la misma, acercada a la media de su posición según κ (sección 2)
--   credibility   peso de sus propios datos, m / (m + κ): 0 = todo media, 1 = todo suyo
--   percentile_*  solo con 450 minutos o más, frente a los de su posición y temporada
--                 (sección 4), en las 5 ligas y dentro de su liga. En las métricas donde
--                 menos es mejor, el percentil ya está invertido: 100 siempre es bueno.
{% set min_minutes = var('min_minutes_percentile') %}

with rates as (
    select
        *,
        sum(value) over g / sum(exposure) over g    as group_mean
    from {{ ref('int_player_season_metric') }}
    window g as (partition by stats_source, position_group, metric_key, season)
),

shrunk as (
    select
        r.*,
        r.value / r.exposure                                                as value_raw,
        case when c.kappa is null then r.group_mean
            else (r.value + c.kappa * r.group_mean) / (r.exposure + c.kappa)
        end                                                                 as value_shrunk,
        case when c.kappa is null then 0
            else r.exposure / (r.exposure + c.kappa)
        end                                                                 as credibility,
        m.lower_is_better,
        r.season_minutes >= {{ min_minutes }}                               as is_ranked
    from rates as r
    inner join {{ ref('metric_credibility') }} as c
        using (stats_source, position_group, metric_key)
    inner join {{ ref('metrics') }} as m using (metric_key)
),

-- Percentil con los empates a medias: (los que quedan por debajo + la mitad de los
-- empatados, contándose a sí mismo) / N. Queda siempre entre 0 y 100 sin tocarlos.
ranked as (
    select
        player_key,
        season,
        metric_key,
        count(*) over pos                                                   as ranked_players,
        count(*) over league                                                as ranked_players_league,
        100 * (rank() over (pos order by score) - 1 + count(*) over (pos_tie) / 2.0)
            / count(*) over pos                                             as percentile,
        100 * (rank() over (league order by score) - 1 + count(*) over (league_tie) / 2.0)
            / count(*) over league                                          as percentile_league
    from (
        select *, case when lower_is_better then -1 else 1 end * round(value_shrunk, 10) as score
        from shrunk
        where is_ranked
    )
    window
        pos as (partition by season, position_group, metric_key),
        league as (partition by season, position_group, metric_key, league_key),
        pos_tie as (partition by season, position_group, metric_key, score),
        league_tie as (partition by season, position_group, metric_key, league_key, score)
)

select
    s.player_key || '@' || cast(s.season as varchar) || '@' || s.metric_key as player_season_metric_key,
    s.player_key,
    s.season,
    s.metric_key,
    s.stats_source,
    s.position_group,
    s.league_key,
    s.season_minutes,
    s.exposure,
    s.value_raw,
    s.value_shrunk,
    s.group_mean,
    s.credibility,
    r.percentile,
    r.percentile_league,
    r.ranked_players,
    r.ranked_players_league
from shrunk as s
left join ranked as r using (player_key, season, metric_key)
