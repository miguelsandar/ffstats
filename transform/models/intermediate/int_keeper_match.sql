-- Portero × partido (Understat): tiros sin penalti que recibió mientras estaba en el campo.
--
-- Understat no publica métricas de portero, pero fct_shot tiene todos los tiros del rival.
-- Si hubo cambio de portero, los tiros hasta el minuto del cambio son del titular y el
-- resto, del suplente. Sin penaltis ni autogoles: no miden lo mismo.
with keepers as (
    select
        m.player_match_key,
        m.fixture_id,
        m.club_id,
        m.is_starter,
        m.minutes,
        max(m.minutes) filter (where m.is_starter)
            over (partition by m.fixture_id, m.club_id)             as starter_minutes
    from {{ ref('fct_player_match') }} as m
    inner join {{ ref('dim_player') }} as p using (player_key)
    where m.position_group = 'POR'
        or (not m.is_starter and p.tm_position_group = 'POR')
),

shots as (
    select fixture_id, opponent_club_id as club_id, minute, result, is_goal, understat_xg
    from {{ ref('fct_shot') }}
    where not is_penalty
)

select
    k.player_match_key,
    count(s.minute) filter (where s.result = 'SavedShot')           as keeper_saves,
    count(s.minute) filter (where s.result in ('SavedShot', 'Goal')) as keeper_sot_faced,
    coalesce(sum(s.understat_xg), 0)                                as keeper_npxg_faced,
    count(s.minute) filter (where s.is_goal)                        as keeper_np_goals_conceded
from keepers as k
left join shots as s
    on s.fixture_id = k.fixture_id
    and s.club_id = k.club_id
    and case
        when k.is_starter then k.minutes >= 90 or s.minute <= k.minutes
        else s.minute > k.starter_minutes
    end
group by k.player_match_key
