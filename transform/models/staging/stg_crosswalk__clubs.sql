select
    competition_id,
    name            as understat_team_name,
    club_id,
    confidence
from {{ source('crosswalk', 'clubs') }}
