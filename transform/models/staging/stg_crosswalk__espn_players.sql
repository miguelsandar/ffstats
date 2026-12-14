select
    espn_player_id,
    tm_player_id,
    method,
    name_score,
    player_name             as espn_name,
    tm_name,
    same_citizenship
from {{ source('crosswalk', 'espn_players') }}
