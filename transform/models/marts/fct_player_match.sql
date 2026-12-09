-- Grano: jugador × partido (Understat). Hecho base del que salen todas las agregaciones.
with penalties as (
    -- npxG = xG sin penaltis: los penaltis dicen poco del jugador y mucho de quién los tira
    select
        fixture_id,
        understat_player_id,
        count(*)                        as penalties_taken,
        count(*) filter (where is_goal) as penalty_goals,
        sum(xg)                         as penalty_xg
    from {{ ref('stg_understat__shots') }}
    where is_penalty
    group by all
)

select
    i.player_key || '@' || cast(a.fixture_id as varchar)   as player_match_key,
    a.fixture_id,
    i.player_key,
    a.understat_player_id,
    s.tm_game_id,
    s.league_key,
    s.season,
    s.match_date,
    s.club_id,
    s.opponent_club_id,
    s.is_home,
    a.is_starter,
    a.position_code,
    pos.position_group,
    a.minutes,
    a.goals,
    a.goals - coalesce(p.penalty_goals, 0)                  as np_goals,
    a.own_goals,
    a.shots,
    a.shots - coalesce(p.penalties_taken, 0)                as np_shots,
    coalesce(p.penalties_taken, 0)                          as penalties_taken,
    coalesce(p.penalty_goals, 0)                            as penalty_goals,
    a.key_passes,
    a.assists,
    a.xg,
    greatest(a.xg - coalesce(p.penalty_xg, 0), 0)           as npxg,
    a.xa,
    a.xg_chain,
    a.xg_buildup,
    a.yellow_cards,
    a.red_cards
from {{ ref('stg_understat__appearances') }} as a
left join {{ ref('int_fixture_sides') }} as s
    on s.fixture_id = a.fixture_id and s.side = a.side
left join {{ ref('int_player_identity') }} as i using (understat_player_id)
left join penalties as p
    on p.fixture_id = a.fixture_id and p.understat_player_id = a.understat_player_id
left join {{ ref('understat_positions') }} as pos using (position_code)
