-- Grano: partido × equipo. Base para clasificaciones y para el rating de jugadores
-- (diferencia de xG del equipo con cada jugador en el campo) de fases posteriores.
select
    cast(fixture_id as varchar) || '-' || side      as team_match_key,
    fixture_id,
    tm_game_id,
    league_key,
    season,
    match_date,
    club_id,
    opponent_club_id,
    is_home,
    goals_for,
    goals_against,
    case
        when goals_for > goals_against then 3
        when goals_for = goals_against then 1
        else 0
    end                                             as points,
    xg_for,
    xg_against,
    xg_for - xg_against                             as xg_diff,
    xg_unreliable,
    result_note
from {{ ref('int_fixture_sides') }}
