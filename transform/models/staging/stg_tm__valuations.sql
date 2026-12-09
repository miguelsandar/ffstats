-- Cada vez que Transfermarkt revisa el valor de un jugador queda una fila.
select
    player_id                               as tm_player_id,
    date                                    as valued_on,
    market_value_in_eur                     as market_value_eur,
    current_club_id                         as club_id,
    current_club_name                       as club_name,
    player_club_domestic_competition_id     as competition_id
from {{ source('transfermarkt', 'player_valuations') }}
