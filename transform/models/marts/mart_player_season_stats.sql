-- Tabla ancha para el análisis por club (la de la web, con todos los clubes sumados, es
-- mart_player_season): una fila por jugador × temporada × club con datos descriptivos, métricas por 90 minutos y valor de mercado al cierre
-- de la temporada (consulta point-in-time sobre la SCD2).
--
-- Temporadas 2017/18 a 2025/26 con datos de Understat (xG) y temporada en curso con
-- datos de ESPN (sin xG): stats_source lo indica. En la temporada en curso, el valor de
-- mercado es el último conocido (Transfermarkt está congelado desde julio de 2026).
--
-- Las tasas por 90 son brutas. Las contraídas (docs/metodologia.md, sección 2) están en
-- fct_player_season_metric.
with season_value as (
    select
        f.player_season_key,
        h.market_value_eur,
        h.club_name     as tm_club_name_at_value
    from {{ ref('fct_player_season') }} as f
    inner join {{ ref('dim_season') }} as s using (season)
    inner join {{ ref('dim_player_history') }} as h
        on h.player_key = f.player_key
        and s.ends_on >= h.valid_from
        and s.ends_on < h.valid_to
)

select
    f.player_season_key,
    f.player_key,
    p.player_name,
    f.season,
    s.season_label,
    f.stats_source,
    f.league_key,
    l.league_name,
    f.club_id,
    c.club_name,
    f.position_group,
    f.primary_position_code,
    f.position_source,
    f.position_share,
    p.date_of_birth,
    round(date_diff('day', p.date_of_birth, make_date(f.season, 9, 1)) / 365.25, 1)
                                                    as age_at_season_start,
    p.nationality,
    p.foot,
    p.height_cm,
    f.matches,
    f.starts,
    f.minutes,
    f.goals,
    f.np_goals,
    f.assists,
    f.shots,
    f.np_shots,
    f.key_passes,
    f.xg,
    f.npxg,
    f.xa,
    f.xg_chain,
    f.xg_buildup,
    f.yellow_cards,
    f.red_cards,
    f.shots_on_target,
    f.fouls_committed,
    f.fouls_suffered,
    f.offsides,
    f.saves,
    f.goals_conceded,
    {%- for m in ['goals', 'np_goals', 'assists', 'shots', 'np_shots', 'shots_on_target',
                  'key_passes', 'xg', 'npxg', 'xa', 'xg_chain', 'xg_buildup',
                  'fouls_committed', 'fouls_suffered'] %}
    case when f.minutes > 0 then f.{{ m }} * 90.0 / f.minutes end as {{ m }}_p90,
    {%- endfor %}
    f.npxg / nullif(f.np_shots, 0)                  as npxg_per_shot,
    f.np_goals - f.npxg                             as np_goals_minus_npxg,
    f.assists - f.xa                                as assists_minus_xa,
    v.market_value_eur                              as market_value_at_season_end_eur
from {{ ref('fct_player_season') }} as f
inner join {{ ref('dim_player') }} as p using (player_key)
inner join {{ ref('dim_season') }} as s using (season)
inner join {{ ref('dim_league') }} as l using (league_key)
left join {{ ref('dim_club') }} as c using (club_id)
left join season_value as v using (player_season_key)
