-- Grano: jugador × partido de ESPN (temporada en curso), solo quien ha jugado.
-- Sin xG: ESPN no lo tiene. Los minutos vienen calculados de silver.
with matches as (
    select
        event_id,
        home_team_id,
        away_team_id
    from {{ ref('stg_espn__matches') }}
),

-- Líneas de la formación de cada equipo en cada partido: '4-2-3-1' → [4, 2, 3, 1].
-- La casilla de ESPN se interpreta con ellas (seed espn_positions):
--   · LM/RM: carrileros (LAT) con tres centrales; si no, MC si su línea es de 2-3
--     jugadores (doble pivote del 4-2-3-1, interiores del 4-3-3) y EXT si es de 4-5
--     (4-4-2, 4-1-4-1, 5-4-1). Su línea es la primera de medios con 2 o más.
--   · SW: el pivote (MC) si la segunda línea es de un jugador (3-1-4-2, 4-1-3-2).
--   · Parejas de delanteros (CF-L/CF-R, LCF/RCF): DC con dos puntas, EXT con tres
--     (3-4-3) y MC detrás de un único punta (3-4-2-1, 4-3-2-1, 4-4-1-1).
lineups as (
    select distinct
        event_id,
        espn_team_id,
        list_transform(string_split(formation, '-'), lambda x: try_cast(x as integer)) as lines
    from {{ ref('stg_espn__player_matches') }}
    where is_starter and formation is not null
),

shapes as (
    select
        event_id,
        espn_team_id,
        lines[1]                                                        as defenders,
        lines[2]                                                        as second_line,
        lines[len(lines)]                                               as forwards,
        coalesce(list_filter(lines[2:len(lines) - 1], lambda x: x >= 2)[1], 0) as wide_mid_line
    from lineups
)

select
    i.player_key || '@es-' || cast(pm.event_id as varchar)  as player_match_key,
    pm.event_id,
    i.player_key,
    pm.espn_player_id,
    pm.league_key,
    pm.season,
    pm.match_date,
    club.club_id,
    opp.club_id                                             as opponent_club_id,
    pm.espn_team_id,
    case when pm.side = 'h' then m.away_team_id else m.home_team_id end
                                                            as opponent_espn_team_id,
    pm.side = 'h'                                           as is_home,
    pm.is_starter,
    pm.position_code,
    case
        when pm.position_code in ('LM', 'RM') and l.defenders = 3 then 'LAT'
        when pm.position_code in ('LM', 'RM') and l.wide_mid_line >= 4 then 'EXT'
        when pm.position_code in ('LM', 'RM') and l.wide_mid_line between 2 and 3 then 'MC'
        when pm.position_code = 'SW' and l.second_line = 1 then 'MC'
        when pm.position_code in ('CF-L', 'CF-R', 'LCF', 'RCF') and l.forwards >= 3 then 'EXT'
        when pm.position_code in ('CF-L', 'CF-R', 'LCF', 'RCF') and l.forwards = 1 then 'MC'
        else pos.position_group
    end                                                     as position_group,
    pm.minute_on,
    pm.minute_off,
    pm.minutes,
    pm.goals,
    pm.assists,
    pm.own_goals,
    pm.shots,
    pm.shots_on_target,
    pm.fouls_committed,
    pm.fouls_suffered,
    pm.offsides,
    pm.yellow_cards,
    pm.red_cards,
    pm.saves,
    pm.goals_conceded,
    pm.shots_faced
from {{ ref('stg_espn__player_matches') }} as pm
inner join matches as m using (event_id)
left join shapes as l using (event_id, espn_team_id)
left join {{ ref('int_espn_player_identity') }} as i using (espn_player_id)
left join {{ ref('stg_crosswalk__espn_clubs') }} as club
    on club.espn_team_id = pm.espn_team_id
left join {{ ref('stg_crosswalk__espn_clubs') }} as opp
    on opp.espn_team_id = case when pm.side = 'h' then m.away_team_id else m.home_team_id end
left join {{ ref('espn_positions') }} as pos using (position_code)
where pm.minutes > 0
