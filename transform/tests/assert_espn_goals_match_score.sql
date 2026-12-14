-- Goles de los jugadores + autogoles del rival = marcador del partido en ESPN.
with player_goals as (
    select
        event_id,
        espn_team_id,
        sum(goals)      as goals,
        sum(own_goals)  as own_goals
    from {{ ref('stg_espn__player_matches') }}
    group by event_id, espn_team_id
),

sides as (
    select event_id, home_team_id as team_id, away_team_id as rival_id, home_goals as goals
    from {{ ref('stg_espn__matches') }}
    union all
    select event_id, away_team_id, home_team_id, away_goals
    from {{ ref('stg_espn__matches') }}
)

select s.event_id, s.team_id, s.goals, g.goals as player_goals, o.own_goals as rival_own_goals
from sides as s
left join player_goals as g on g.event_id = s.event_id and g.espn_team_id = s.team_id
left join player_goals as o on o.event_id = s.event_id and o.espn_team_id = s.rival_id
where s.goals <> coalesce(g.goals, 0) + coalesce(o.own_goals, 0)
