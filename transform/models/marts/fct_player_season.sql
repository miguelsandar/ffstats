-- Grano: jugador × temporada × liga × club. Si un jugador cambia de club en invierno
-- dentro de la misma liga, tiene dos filas. Con todos los clubes sumados: agg_player_season.
--
-- Hecho conformado: Understat da las temporadas 2017/18 a 2025/26 (con xG) y ESPN la
-- temporada en curso (sin xG, pero con tiros a puerta, faltas y paradas).
-- stats_source dice de dónde sale cada fila; las medidas que una fuente no tiene son nulas.
--
-- Posición de la temporada: ver macros/player_season_aggregate.sql. Si nunca fue titular,
-- se usa la posición de Transfermarkt (position_source lo indica).
{% set grain = 'player_key, season, league_key, club_id' %}

with {{ player_season_ctes(grain) }}

select
    t.player_key || '@' || cast(t.season as varchar) || '@' || cast(t.club_id as varchar)
                                                    as player_season_key,
    t.*,
    pc.position_code                                as primary_position_code,
    coalesce(pg.position_group, p.tm_position_group) as position_group,
    case
        when pg.position_group is not null then t.stats_source
        when p.tm_position_group is not null then 'transfermarkt'
    end                                             as position_source,
    pg.position_share
from totals as t
left join primary_group as pg using ({{ grain }})
left join primary_code as pc using ({{ grain }})
left join {{ ref('dim_player') }} as p using (player_key)
