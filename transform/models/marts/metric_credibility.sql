-- Minutos de credibilidad (κ) de cada métrica y posición: docs/metodologia.md, sección 2.
--
-- Cada temporada de un jugador se parte en dos mitades (partidos alternos) con tasas
-- x_a y x_b, y peso h = m_a·m_b / (m_a + m_b). Juntando todas las temporadas:
--   habilidad τ² = Σ h (x_a − μ)(x_b − μ) / Σ h     lo que se repite entre las mitades
--   ruido     φ  = Σ m h (x_a − x_b)² / Σ m         lo que no se repite
--   κ = φ / τ²
-- con μ la media del grupo en esa temporada. Si τ² ≤ 0, los datos no distinguen a unos
-- jugadores de otros en esa métrica: κ queda nulo y todos reciben la media del grupo.
--
-- No se usa la dispersión entre partidos (Bühlmann-Straub clásico) porque el ruido de las
-- apariciones muy cortas sale inflado: los minutos no cuentan el añadido.
-- κ está en minutos salvo en npxg_per_shot (tiros) y save_pct (tiros a puerta).
with player_rates as (
    select
        *,
        sum(value) over g / sum(exposure) over g                as group_mean
    from {{ ref('int_player_season_metric') }}
    window g as (partition by stats_source, position_group, metric_key, season)
),

halves as (
    select
        stats_source,
        position_group,
        metric_key,
        exposure,
        exposure_a * exposure_b / exposure                      as half_weight,
        value_a / exposure_a - group_mean                       as deviation_a,
        value_b / exposure_b - group_mean                       as deviation_b
    from player_rates
    where exposure_a > 0 and exposure_b > 0
),

variances as (
    select
        stats_source,
        position_group,
        metric_key,
        count(*)                                                as player_seasons,
        sum(half_weight * deviation_a * deviation_b) / sum(half_weight)
                                                                as skill_variance,
        sum(exposure * half_weight * power(deviation_a - deviation_b, 2)) / sum(exposure)
                                                                as noise_variance
    from halves
    group by all
)

select
    stats_source || '@' || position_group || '@' || metric_key  as credibility_key,
    stats_source,
    position_group,
    metric_key,
    player_seasons,
    skill_variance,
    noise_variance,
    case when skill_variance > 0 then noise_variance / skill_variance end as kappa
from variances
