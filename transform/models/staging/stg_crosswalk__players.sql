select
    understat_id    as understat_player_id,
    tm_id           as tm_player_id,
    votes,
    total_votes,
    confidence,
    understat_name,
    tm_name,
    status,
    accepted
from {{ source('crosswalk', 'players') }}
