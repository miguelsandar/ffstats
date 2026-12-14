-- Cada alineación de ESPN trae su formación ('4-2-3-1') y once titulares: las líneas
-- de la formación suman 10 jugadores de campo. Sin esto, la regla de posiciones de
-- fct_player_match_espn leería mal las líneas.
with lineups as (
    select
        event_id,
        espn_team_id,
        any_value(formation)                                         as formation,
        count(*)                                                     as starters
    from {{ ref('stg_espn__player_matches') }}
    where is_starter
    group by event_id, espn_team_id
)

select *
from lineups
where formation is null
   or starters <> 11
   or list_sum(list_transform(string_split(formation, '-'), lambda x: try_cast(x as integer))) <> 10
