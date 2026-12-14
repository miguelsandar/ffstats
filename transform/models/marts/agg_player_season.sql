-- Grano: jugador × temporada, con todos sus clubes y ligas sumados. Es la tabla de la web
-- y de los modelos: cada jugador sale una sola vez por temporada.
--
-- club_id y league_key son los del club con más minutos (sirven para el percentil "en su
-- liga"); club_ids lista todos, de más a menos minutos.
{% set grain = 'player_key, season' %}

with {{ player_season_ctes(grain) }},

clubs as (
    select
        player_key,
        season,
        arg_max(club_id, minutes)                       as club_id,
        arg_max(league_key, minutes)                    as league_key,
        list(club_id order by minutes desc, club_id)    as club_ids
    from {{ ref('fct_player_season') }}
    group by player_key, season
)

select
    t.player_key || '@' || cast(t.season as varchar) as player_season_total_key,
    t.*,
    c.club_id,
    c.league_key,
    c.club_ids,
    pc.position_code                                as primary_position_code,
    coalesce(pg.position_group, p.tm_position_group) as position_group,
    pg.position_share
from totals as t
inner join clubs as c using (player_key, season)
left join primary_group as pg using (player_key, season)
left join primary_code as pc using (player_key, season)
left join {{ ref('dim_player') }} as p using (player_key)
