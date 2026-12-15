{{ config(tags=["sportmonks"]) }}

-- Totales de la temporada 2026/27 según Sportmonks, en la foto del 2 de diciembre.
-- Su xG es de otro modelo que el de Understat: no se mezclan.
select
    player_id               as sm_player_id,
    player                  as player_name,
    club_id                 as sm_club_id,
    club                    as club_name,
    competition             as league_slug,
    season,
    snapshot_date,
    appearances,
    minutes,
    goals,
    assists,
    shots,
    xg
from {{ source('sportmonks', 'players') }}
