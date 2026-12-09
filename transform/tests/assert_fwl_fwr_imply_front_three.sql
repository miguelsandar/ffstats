-- Premisa del seed understat_positions: FWL/FWR son extremos de un tridente.
-- Si un equipo alinea FWL/FWR sin exactamente un FW, la premisa deja de valer.
with lineups as (
    select
        fixture_id,
        club_id,
        count(*) filter (where position_code = 'FW')            as centre_forwards,
        count(*) filter (where position_code in ('FWL', 'FWR')) as wide_forwards
    from {{ ref('fct_player_match') }}
    where is_starter
    group by fixture_id, club_id
)

select *
from lineups
where wide_forwards > 0 and centre_forwards <> 1
