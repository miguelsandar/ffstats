-- Un equipo juega ~990 minutos por partido (11 × 90 más el añadido que registra
-- Understat). Fuera de [800, 1000] habría jugadores perdidos o duplicados.
select fixture_id, club_id, sum(minutes) as team_minutes
from {{ ref('fct_player_match') }}
group by fixture_id, club_id
having sum(minutes) not between 800 and 1000
