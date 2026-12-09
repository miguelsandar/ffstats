select
    club_id,
    name                        as club_full_name,
    club_code,
    domestic_competition_id,
    stadium_name,
    stadium_seats,
    last_season,
    url                         as tm_url
from {{ source('transfermarkt', 'clubs') }}
