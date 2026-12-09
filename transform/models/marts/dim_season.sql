-- Temporadas como dimensión: 2025 es la 2025/26, que va del 1 de julio al 30 de junio.
select
    cast(season as integer)                                         as season,
    cast(season as varchar) || '/' || right(cast(season + 1 as varchar), 2) as season_label,
    make_date(cast(season as integer), 7, 1)                        as starts_on,
    make_date(cast(season as integer) + 1, 6, 30)                   as ends_on,
    season = {{ var('reference_season') }}                          as is_reference,
    season = {{ var('current_season') }}                            as is_current,
    season < {{ var('current_season') }}                            as is_complete
from range({{ var('first_season') }}, {{ var('current_season') }} + 1) as t(season)
