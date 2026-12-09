-- Quitar los penaltis nunca puede dar más xG, más goles ni más tiros que el total.
select player_season_key, xg, npxg, goals, np_goals, shots, np_shots
from {{ ref('fct_player_season') }}
where npxg > xg + 1e-9
   or np_goals < 0 or np_goals > goals
   or np_shots < 0 or np_shots > shots
