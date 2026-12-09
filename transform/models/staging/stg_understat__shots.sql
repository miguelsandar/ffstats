-- Una fila por tiro. Understat mide el campo de 0 a 1 en los dos ejes, con la
-- portería atacada en x = 1. Se pasa a metros con un campo estándar de 105 x 68.
with shots as (
    select
        shot_id,
        fixture_id,
        player_id                    as understat_player_id,
        player                       as player_name,
        competition                  as league_slug,
        season,
        side,
        minute,
        result,
        situation,
        shot_type,
        nullif(last_action, 'None')  as last_action,
        nullif(assisted_by, 'None')  as assisted_by,
        x,
        y,
        understat_xg                 as xg,
        (1 - x) * 105                as goal_line_m,  -- distancia a la línea de gol
        (y - 0.5) * 68               as lateral_m     -- desvío respecto al centro de la portería
    from {{ source('understat', 'shots') }}
)

select
    * exclude (goal_line_m, lateral_m),
    result = 'Goal'          as is_goal,
    result = 'OwnGoal'       as is_own_goal,
    situation = 'Penalty'    as is_penalty,
    sqrt(pow(goal_line_m, 2) + pow(lateral_m, 2)) as distance_m,
    -- ángulo con el que se ve la portería (7,32 m) desde el punto de tiro
    atan2(
        7.32 * goal_line_m,
        pow(goal_line_m, 2) + pow(lateral_m, 2) - pow(3.66, 2)
    )                        as angle_rad
from shots
