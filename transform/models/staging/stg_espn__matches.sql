select
    event_id,
    league_key,
    season,
    match_date,
    status,
    home_team_id,
    home_team_name,
    away_team_id,
    away_team_name,
    home_goals,
    away_goals
from {{ source('espn', 'matches') }}
