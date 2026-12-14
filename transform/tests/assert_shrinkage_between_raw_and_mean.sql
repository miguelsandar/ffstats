-- La tasa contraída está siempre entre la bruta y la media de la posición, y más cerca de
-- la bruta cuanto mayor es la credibilidad.
select *
from {{ ref('fct_player_season_metric') }}
where credibility not between 0 and 1
    or value_shrunk < least(value_raw, group_mean) - 1e-9
    or value_shrunk > greatest(value_raw, group_mean) + 1e-9
    or abs(value_shrunk - (credibility * value_raw + (1 - credibility) * group_mean)) > 1e-9
