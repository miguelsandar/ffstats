-- Tabla de la web: una fila por jugador × temporada (todos sus clubes sumados) con datos
-- descriptivos, totales y valor de mercado al cierre de la temporada (consulta
-- point-in-time sobre la SCD2). Las tasas, contraídas y con percentil, están en
-- fct_player_season_metric. El detalle por club, en mart_player_season_stats.
--
-- En la temporada en curso, el valor es el último conocido (Transfermarkt está congelado
-- desde julio de 2026).
with season_value as (
    select
        a.player_key,
        a.season,
        h.market_value_eur
    from {{ ref('agg_player_season') }} as a
    inner join {{ ref('dim_season') }} as s using (season)
    inner join {{ ref('dim_player_history') }} as h
        on h.player_key = a.player_key
        and s.ends_on >= h.valid_from
        and s.ends_on < h.valid_to
),

club_names as (
    select
        a.player_key,
        a.season,
        list(c.club_name order by u.position)   as club_names
    from {{ ref('agg_player_season') }} as a,
        unnest(a.club_ids) with ordinality as u (club_id, position)
    inner join {{ ref('dim_club') }} as c on c.club_id = u.club_id
    group by all
)

select
    a.player_season_total_key,
    a.player_key,
    p.player_name,
    a.season,
    s.season_label,
    a.stats_source,
    a.league_key,
    l.league_name,
    a.club_id,
    a.club_ids,
    n.club_names[1]                                 as club_name,
    n.club_names,
    a.position_group,
    a.primary_position_code,
    a.position_share,
    p.date_of_birth,
    floor(date_diff('day', p.date_of_birth, make_date(a.season, 9, 1)) / 365.25)::integer
                                                    as age_at_season_start,
    p.nationality,
    p.foot,
    p.height_cm,
    a.matches,
    a.starts,
    a.minutes,
    a.goals,
    a.penalty_goals,
    a.assists,
    a.yellow_cards,
    a.red_cards,
    v.market_value_eur
from {{ ref('agg_player_season') }} as a
inner join {{ ref('dim_player') }} as p using (player_key)
inner join {{ ref('dim_season') }} as s using (season)
inner join {{ ref('dim_league') }} as l using (league_key)
left join club_names as n using (player_key, season)
left join season_value as v using (player_key, season)
