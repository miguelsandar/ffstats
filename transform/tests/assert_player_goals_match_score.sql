-- Goles de los jugadores + autogoles del rival = marcador del partido.
-- Solo se toleran diferencias en partidos con resultado administrativo (result_note).
with player_goals as (
    select
        fixture_id,
        club_id,
        sum(goals)      as goals,
        sum(own_goals)  as own_goals
    from {{ ref('fct_player_match') }}
    group by fixture_id, club_id
)

select t.fixture_id, t.club_id, t.goals_for, g.goals, o.own_goals as rival_own_goals
from {{ ref('fct_team_match') }} as t
inner join player_goals as g using (fixture_id, club_id)
inner join player_goals as o
    on o.fixture_id = t.fixture_id and o.club_id = t.opponent_club_id
where t.goals_for <> g.goals + o.own_goals
  and t.result_note is null
