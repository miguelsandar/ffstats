-- Una fila por partido. El marcador es el oficial (puede diferir del jugado: ver result_note).
select
    fixture_id,
    understat_id                                        as understat_match_id,
    competition                                         as league_slug,
    season,
    try_cast(left(date, 10) as date)                    as match_date,
    home                                                as home_team_name,
    away                                                as away_team_name,
    try_cast(split_part(score, '-', 1) as integer)      as home_goals,
    try_cast(split_part(score, '-', 2) as integer)      as away_goals,
    home_xg,
    away_xg,
    home_win_probability,
    draw_probability,
    away_win_probability,
    totals_unreliable                                   as xg_unreliable,
    xg_note,
    result_note
from {{ source('understat', 'fixtures') }}
