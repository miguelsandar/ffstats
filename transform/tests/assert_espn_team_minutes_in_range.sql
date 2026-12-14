-- Con los minutos calculados (11 × 90 más 1 por cada cambio en el añadido), un equipo
-- suma entre 800 y 1.000 minutos por partido; menos solo con expulsiones tempranas.
select event_id, espn_team_id, sum(minutes) as team_minutes
from {{ ref('fct_player_match_espn') }}
group by event_id, espn_team_id
having sum(minutes) not between 800 and 1000
