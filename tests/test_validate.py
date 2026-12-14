"""La contracción recupera lo que sabemos cuando los datos se generan con un κ conocido."""

import numpy as np
import pytest

from ffstats.validate import shrink, split_half_kappa


def _simulate(skill_sd: float, noise: float, players: int = 60_000, seed: int = 7):
    """Jugadores con una tasa real propia y dos mitades observadas con ruido φ / minutos."""
    rng = np.random.default_rng(seed)
    mean = np.full(players, 0.4)
    skill = mean + rng.normal(0, skill_sd, players)
    ea, eb = rng.uniform(200, 1700, (2, players))
    rate_a = skill + rng.normal(0, np.sqrt(noise / ea))
    rate_b = skill + rng.normal(0, np.sqrt(noise / eb))
    return skill, mean, ea, rate_a * ea, eb, rate_b * eb


def test_split_half_kappa_recovers_the_true_ratio():
    # κ real = φ / τ² = 30 / 0,2² = 750 minutos
    _, mean, ea, va, eb, vb = _simulate(skill_sd=0.2, noise=30.0)
    assert split_half_kappa(ea, va, eb, vb, mean) == pytest.approx(750, rel=0.05)


def test_kappa_is_infinite_when_halves_do_not_agree():
    # Quien va bien en una mitad va mal en la otra: no hay nada que se repita
    e = np.full(4, 900.0)
    up = np.array([0.6, 0.2, 0.6, 0.2])
    kappa = split_half_kappa(e, up * e, e, (0.8 - up) * e, np.full(4, 0.4))
    assert kappa == float("inf")
    assert shrink(up * e, e, np.full(4, 0.4), kappa) == pytest.approx([0.4] * 4)


def test_kappa_ignores_players_with_a_single_half():
    _, mean, ea, va, eb, vb = _simulate(skill_sd=0.2, noise=30.0, players=500)
    expected = split_half_kappa(ea, va, eb, vb, mean)
    extra = [np.append(x, y) for x, y in ((ea, 2), (va, 180), (eb, 0), (vb, 0), (mean, 0.4))]
    assert split_half_kappa(*extra) == pytest.approx(expected)


def test_shrunk_rate_is_closer_to_the_true_skill_than_raw_or_mean():
    skill, mean, ea, va, eb, vb = _simulate(skill_sd=0.2, noise=30.0)
    value, exposure = va + vb, ea + eb
    shrunk = shrink(value, exposure, mean, 750)
    error = lambda x: np.mean((x - skill) ** 2)  # noqa: E731
    assert error(shrunk) < error(value / exposure)
    assert error(shrunk) < error(mean)


def test_two_goals_in_two_minutes_stay_close_to_the_mean():
    rate = shrink(np.array([180.0]), np.array([2.0]), np.array([0.4]), 1800)[0]
    assert 0.4 < rate < 0.51  # la tasa bruta sería de 90 goles por partido
