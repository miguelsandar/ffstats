-- Plantillas semanales de ESPN: jugador × equipo × instantánea, con los totales de la
-- temporada en liga. ESPN deja nulas las estadísticas de quien no ha jugado.
select
    espn_player_id,
    player_name,
    full_name,
    date_of_birth,
    citizenship,
    position            as espn_position,
    espn_team_id,
    team_name,
    league_key,
    season,
    snapshot_date
from {{ source('espn', 'players') }}
