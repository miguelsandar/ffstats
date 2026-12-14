-- Una fila por jugador (player_key). Atributos estables o "actuales" de Transfermarkt;
-- lo que cambia con el tiempo (club, valor) está historificado en dim_player_history.
--
-- Une las dos vías de identidad: Understat (2017-2026) y ESPN (temporada en curso).
-- Un mismo jugador cruzado con Transfermarkt en las dos tiene una sola clave 'tm-<id>'.
-- Si no se cruzó, la clave es 'us-<id Understat>' o 'es-<id ESPN>'.
with understat as (
    select
        player_key,
        any_value(tm_player_id)                                 as tm_player_id,
        list(understat_player_id order by understat_player_id)  as understat_player_ids,
        arg_max(understat_name, last_season)                    as understat_name,
        min(first_season)                                       as first_season,
        max(last_season)                                        as last_season,
        min(crosswalk_status)                                   as crosswalk_status,
        min(crosswalk_confidence)                               as crosswalk_confidence
    from {{ ref('int_player_identity') }}
    group by player_key
),

espn as (
    select * from {{ ref('int_espn_player_identity') }}
),

keys as (
    select
        player_key,
        coalesce(u.tm_player_id, e.tm_player_id)                as tm_player_id,
        u.understat_player_ids,
        e.espn_player_id,
        u.understat_name,
        e.espn_name,
        e.date_of_birth                                         as espn_date_of_birth,
        e.citizenship                                           as espn_citizenship,
        least(coalesce(u.first_season, e.first_season), coalesce(e.first_season, u.first_season))
                                                                as first_season,
        greatest(coalesce(u.last_season, e.last_season), coalesce(e.last_season, u.last_season))
                                                                as last_season,
        u.crosswalk_status,
        u.crosswalk_confidence,
        e.espn_crosswalk_method
    from understat as u
    full outer join espn as e using (player_key)
)

select
    k.player_key,
    k.tm_player_id,
    k.understat_player_ids,
    k.espn_player_id,
    coalesce(t.player_name, k.understat_name, k.espn_name)  as player_name,
    k.understat_name,
    k.espn_name,
    t.first_name,
    t.last_name,
    coalesce(t.date_of_birth, k.espn_date_of_birth)         as date_of_birth,
    coalesce(t.nationality, k.espn_citizenship)             as nationality,
    t.country_of_birth,
    t.foot,
    t.height_cm,
    t.tm_position,
    t.tm_sub_position,
    coalesce(
        pos.position_group,
        case when t.tm_position = 'Goalkeeper' then 'POR' end
    )                                                       as tm_position_group,
    t.current_club_id,
    t.current_club_name,
    t.market_value_eur                                      as current_market_value_eur,
    t.highest_market_value_eur,
    t.contract_expires_on,
    t.image_url,
    t.tm_url,
    k.first_season,
    k.last_season,
    k.crosswalk_status,
    k.crosswalk_confidence,
    k.espn_crosswalk_method
from keys as k
left join {{ ref('stg_tm__players') }} as t using (tm_player_id)
left join {{ ref('tm_positions') }} as pos using (tm_sub_position)
