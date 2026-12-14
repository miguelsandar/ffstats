-- Percentiles: entre 0 y 100 sin tocarlos (la sección 5 de la metodología los pasa por la
-- inversa de la normal), de media 50 en cada posición, y justo para quien llega al mínimo
-- de minutos.
with cells as (
    select
        season,
        position_group,
        metric_key,
        avg(percentile)                                         as mean_percentile,
        min(percentile)                                         as lowest,
        max(percentile)                                         as highest,
        min(percentile_league)                                  as lowest_league,
        max(percentile_league)                                  as highest_league,
        count(*) filter (
            where (percentile is not null)
                <> (season_minutes >= {{ var('min_minutes_percentile') }})
        )                                                       as wrongly_ranked
    from {{ ref('fct_player_season_metric') }}
    group by all
)

select *
from cells
where abs(mean_percentile - 50) > 1e-6
    or least(lowest, lowest_league) <= 0
    or greatest(highest, highest_league) >= 100
    or wrongly_ranked > 0
