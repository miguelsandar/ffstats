-- Los goles sin penalti encajados que se reparten entre los porteros son los de los tiros.
-- Solo faltan los encajados sin portero en el campo (p. ej. expulsado sin cambios).
with assigned as (
    select sum(keeper_np_goals_conceded) as goals from {{ ref('int_keeper_match') }}
),

scored as (
    select count(*) as goals from {{ ref('fct_shot') }} where is_goal and not is_penalty
)

select assigned.goals as assigned_goals, scored.goals as scored_goals
from assigned, scored
where assigned.goals not between scored.goals * 0.999 and scored.goals
