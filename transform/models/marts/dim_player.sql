-- Una fila por jugador (player_key). Atributos estables o "actuales" de Transfermarkt;
-- lo que cambia con el tiempo (club, valor) está historificado en dim_player_history.
with per_key as (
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
)

select
    k.player_key,
    k.tm_player_id,
    k.understat_player_ids,
    coalesce(t.player_name, k.understat_name)   as player_name,
    k.understat_name,
    t.first_name,
    t.last_name,
    t.date_of_birth,
    t.nationality,
    t.country_of_birth,
    t.foot,
    t.height_cm,
    t.tm_position,
    t.tm_sub_position,
    coalesce(
        pos.position_group,
        case when t.tm_position = 'Goalkeeper' then 'POR' end
    )                                           as tm_position_group,
    t.current_club_id,
    t.current_club_name,
    t.market_value_eur                          as current_market_value_eur,
    t.highest_market_value_eur,
    t.contract_expires_on,
    t.image_url,
    t.tm_url,
    k.first_season,
    k.last_season,
    k.crosswalk_status,
    k.crosswalk_confidence
from per_key as k
left join {{ ref('stg_tm__players') }} as t using (tm_player_id)
left join {{ ref('tm_positions') }} as pos using (tm_sub_position)
