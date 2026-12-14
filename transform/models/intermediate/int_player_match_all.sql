-- Jugador × partido de todas las fuentes con las columnas comunes, para agregar por
-- temporada: Understat (2017/18 a 2025/26) y ESPN (temporada en curso). Las medidas
-- que una fuente no tiene quedan nulas (union by name).
--
-- keeper_*: solo porteros. Con Understat se calculan desde los tiros recibidos, sin
-- penaltis (int_keeper_match). Con ESPN son sus paradas y goles encajados, con penaltis.
select
    'understat'     as stats_source,
    m.player_key, m.season, m.league_key, m.club_id, m.match_date,
    m.is_starter, m.position_code, m.position_group,
    m.minutes, m.goals, m.np_goals, m.own_goals, m.shots, m.np_shots, m.penalties_taken,
    m.penalty_goals, m.key_passes, m.assists, m.xg, m.npxg, m.xa, m.xg_chain, m.xg_buildup,
    m.yellow_cards, m.red_cards,
    k.keeper_saves, k.keeper_sot_faced, k.keeper_npxg_faced, k.keeper_np_goals_conceded
from {{ ref('fct_player_match') }} as m
left join {{ ref('int_keeper_match') }} as k using (player_match_key)

union all by name

select
    'espn'          as stats_source,
    player_key, season, league_key, club_id, match_date,
    is_starter, position_code, position_group,
    minutes, goals, own_goals, shots, shots_on_target, assists,
    fouls_committed, fouls_suffered, offsides, yellow_cards, red_cards,
    saves, goals_conceded,
    case when position_group = 'POR' then saves end                  as keeper_saves,
    case when position_group = 'POR' then saves + goals_conceded end as keeper_sot_faced
from {{ ref('fct_player_match_espn') }}
