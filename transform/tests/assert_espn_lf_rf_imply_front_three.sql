-- Premisa del seed espn_positions: LF/RF son extremos de un tridente, así que el
-- equipo alinea también un F y ninguna pareja de delanteros (CF-L/CF-R).
with lineups as (
    select
        event_id,
        espn_team_id,
        count(*) filter (where position_code = 'F')                      as centre_forwards,
        count(*) filter (where position_code in ('CF-L', 'CF-R', 'LCF', 'RCF')) as strike_pairs,
        count(*) filter (where position_code in ('LF', 'RF'))            as wide_forwards
    from {{ ref('stg_espn__player_matches') }}
    where is_starter
    group by event_id, espn_team_id
)

select *
from lineups
where wide_forwards > 0 and (centre_forwards <> 1 or strike_pairs > 0)
