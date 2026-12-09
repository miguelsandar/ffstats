select
    key             as league_key,
    name            as league_name,
    country,
    tier,
    transfermarkt   as tm_competition_id,
    xgtables        as league_slug,
    understat       as understat_league,
    espn            as espn_league,
    api_football    as api_football_league_id,
    statsbomb       as statsbomb_competition_id
from {{ source('config', 'leagues') }}
