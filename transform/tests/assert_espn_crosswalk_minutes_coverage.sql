-- Temporada en curso: al menos el 90 % de los minutos de ESPN debe tener jugador
-- cruzado con Transfermarkt. El resto son sobre todo jugadores de equipos recién
-- ascendidos que no están en el dataset de Transfermarkt (congelado en julio de 2026),
-- y conservan su propia clave 'es-<id>'. docs/cruce-identidades.md documenta un 94 %.
select
    sum(f.minutes) filter (where p.tm_player_id is not null) / sum(f.minutes) as coverage
from {{ ref('fct_player_match_espn') }} as f
inner join {{ ref('dim_player') }} as p using (player_key)
having coverage < 0.90
