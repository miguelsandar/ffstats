-- Al menos el 99,9 % de los minutos jugados debe tener jugador cruzado con
-- Transfermarkt (docs/cruce-identidades.md documenta un 99,96 %).
select
    sum(f.minutes) filter (where p.tm_player_id is not null) / sum(f.minutes) as coverage
from {{ ref('fct_player_match') }} as f
inner join {{ ref('dim_player') }} as p using (player_key)
having coverage < 0.999
