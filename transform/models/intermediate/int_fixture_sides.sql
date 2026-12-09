-- Cada partido visto desde los dos equipos: una fila por partido y lado (h/a).
-- Es el puente entre el lado de Understat y el club de Transfermarkt.
with fixtures as (
    select
        f.*,
        g.tm_game_id,
        g.home_club_id,
        g.away_club_id,
        l.league_key
    from {{ ref('stg_understat__fixtures') }} as f
    inner join {{ ref('stg_crosswalk__games') }} as g using (fixture_id)
    inner join {{ ref('stg_config__leagues') }} as l using (league_slug)
)

select
    fixture_id, tm_game_id, league_key, season, match_date,
    'h'             as side,
    true            as is_home,
    home_club_id    as club_id,
    away_club_id    as opponent_club_id,
    home_goals      as goals_for,
    away_goals      as goals_against,
    home_xg         as xg_for,
    away_xg         as xg_against,
    xg_unreliable,
    result_note
from fixtures

union all

select
    fixture_id, tm_game_id, league_key, season, match_date,
    'a'             as side,
    false           as is_home,
    away_club_id    as club_id,
    home_club_id    as opponent_club_id,
    away_goals      as goals_for,
    home_goals      as goals_against,
    away_xg         as xg_for,
    home_xg         as xg_against,
    xg_unreliable,
    result_note
from fixtures
