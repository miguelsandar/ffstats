-- Un equipo por fila (el nombre de la instantánea más reciente).
select
    espn_team_id,
    arg_max(team_name, snapshot_date)       as team_name,
    arg_max(short_name, snapshot_date)      as short_name,
    arg_max(abbreviation, snapshot_date)    as abbreviation,
    arg_max(league_key, snapshot_date)      as league_key
from {{ source('espn', 'teams') }}
group by espn_team_id
