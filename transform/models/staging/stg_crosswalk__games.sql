select
    fixture_id,
    game_id         as tm_game_id,
    competition_id,
    season,
    home_club_id,
    away_club_id,
    date_diff_days
from {{ source('crosswalk', 'games') }}
