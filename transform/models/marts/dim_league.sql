select
    league_key,
    league_name,
    country,
    tier,
    tm_competition_id,
    league_slug,
    understat_league,
    espn_league,
    api_football_league_id,
    statsbomb_competition_id
from {{ ref('stg_config__leagues') }}
