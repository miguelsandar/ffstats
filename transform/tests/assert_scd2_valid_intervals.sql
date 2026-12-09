-- Reglas de la SCD2: intervalos no vacíos, sin huecos ni solapes, y exactamente
-- una versión vigente por jugador.
with ordered as (
    select
        *,
        lead(valid_from) over (partition by player_key order by valid_from) as next_from
    from {{ ref('dim_player_history') }}
)

select player_key, valid_from, valid_to, 'intervalo vacío' as problema
from ordered where valid_from >= valid_to

union all

select player_key, valid_from, valid_to, 'hueco o solape con la versión siguiente'
from ordered where next_from is not null and valid_to <> next_from

union all

select player_key, null, null, 'número de versiones vigentes distinto de 1'
from ordered
group by player_key
having count(*) filter (where is_current) <> 1
