{{ config(tags=["sportmonks"]) }}

-- Foto de la temporada 2026/27 según Sportmonks (xGTables, 2 de diciembre de 2026).
-- Hecho de instantánea periódica (grano: jugador × club × fecha de la foto) que hoy
-- solo tiene una foto, porque xGTables ya no permite recoger más. Su xG es de un
-- modelo distinto al de Understat, así que vive aparte y no se mezcla con él.
select
    i.player_key || '@' || cast(s.sm_club_id as varchar) || '@' || strftime(s.snapshot_date, '%Y-%m-%d')
                            as player_snapshot_key,
    i.player_key,
    s.sm_player_id,
    x.espn_player_id,
    l.league_key,
    s.season,
    s.snapshot_date,
    ec.club_id,
    s.sm_club_id,
    s.appearances,
    s.minutes,
    s.goals,
    s.assists,
    s.shots,
    s.xg
from {{ ref('stg_sportmonks__players') }} as s
inner join {{ ref('stg_config__leagues') }} as l using (league_slug)
inner join {{ ref('stg_crosswalk__sportmonks_players') }} as x using (sm_player_id)
inner join {{ ref('int_espn_player_identity') }} as i using (espn_player_id)
left join {{ ref('stg_crosswalk__sportmonks_clubs') }} as sc using (sm_club_id)
left join {{ ref('stg_crosswalk__espn_clubs') }} as ec on ec.espn_team_id = sc.espn_team_id
