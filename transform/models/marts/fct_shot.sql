-- Grano: tiro. Sin autogoles: Understat los guarda como "tiros" del jugador que se
-- marca en propia puerta, pero no son ocasiones de su equipo.
select
    sh.shot_id,
    sh.fixture_id,
    s.league_key,
    s.season,
    s.match_date,
    i.player_key,
    sh.understat_player_id,
    s.club_id,
    s.opponent_club_id,
    s.is_home,
    sh.minute,
    sh.result,
    sh.is_goal,
    sh.is_penalty,
    sh.situation,
    sh.shot_type,
    sh.last_action,
    sh.assisted_by,
    sh.x,
    sh.y,
    sh.distance_m,
    sh.angle_rad,
    degrees(sh.angle_rad)   as angle_deg,
    sh.xg                   as understat_xg
from {{ ref('stg_understat__shots') }} as sh
left join {{ ref('int_fixture_sides') }} as s
    on s.fixture_id = sh.fixture_id and s.side = sh.side
left join {{ ref('int_player_identity') }} as i using (understat_player_id)
where not sh.is_own_goal
