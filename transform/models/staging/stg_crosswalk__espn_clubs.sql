select
    espn_team_id,
    team_name               as espn_team_name,
    league_key,
    tm_club_id              as club_id,
    tm_club_name            as club_name,
    method,
    votes,
    vote_share
from {{ source('crosswalk', 'espn_clubs') }}
