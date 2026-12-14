-- Validación cruzada de los minutos calculados con ESPN (titularidad, cambios y rojas)
-- contra la foto de Sportmonks: mismos jugadores, partidos anteriores a la foto.
-- El error total no puede pasar del 1 % (documentado: 0,08 %) ni ningún jugador
-- desviarse más de 120 minutos (documentado: 93 como máximo).
with sportmonks as (
    select player_key, min(snapshot_date) as snapshot_date, sum(minutes) as sm_minutes
    from {{ ref('fct_player_season_sportmonks') }}
    group by player_key
),

espn as (
    select f.player_key, sum(f.minutes) as espn_minutes
    from {{ ref('fct_player_match_espn') }} as f
    inner join sportmonks as s
        on s.player_key = f.player_key and f.match_date < s.snapshot_date
    group by f.player_key
),

compared as (
    select s.player_key, s.sm_minutes, coalesce(e.espn_minutes, 0) as espn_minutes
    from sportmonks as s
    left join espn as e using (player_key)
)

select
    sum(abs(sm_minutes - espn_minutes)) / sum(sm_minutes)   as relative_error,
    max(abs(sm_minutes - espn_minutes))                     as worst_player_diff
from compared
having relative_error > 0.01 or worst_player_diff > 120
