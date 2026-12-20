import numpy as np

from retention_lab.experiment import analyse, power, sequential
from retention_lab.models.monitoring import psi


def test_power_formula_matches_simulation():
    n = power.n_per_arm(0.08, 0.01)
    assert 11_000 < n < 12_000
    assert abs(power.simulated_power(n, 0.08, 0.01, reps=3000) - 0.8) < 0.03


def test_mde_inverts_sample_size():
    n = power.n_per_arm(0.1, 0.02)
    assert abs(power.mde(n, 0.1) - 0.02) < 1e-4


def test_cuped_unbiased_and_tighter(rng):
    ests, raws = [], []
    for _ in range(300):
        x = rng.normal(0, 1, 4000)
        t = rng.random(4000) < 0.5
        y = 2 * x + 0.3 * t + rng.normal(0, 1, 4000)
        ests.append(analyse.cuped(y, x, t)["estimate"])
        raws.append(analyse.diff_in_means(y, t)["estimate"])
    assert abs(np.mean(ests) - 0.3) < 0.01
    assert np.std(ests) < 0.6 * np.std(raws)


def test_srm_flags_imbalance():
    assert analyse.srm(5000, 5000)["p_value"] > 0.5
    assert analyse.srm(5300, 4700)["p_value"] < 0.001


def test_ci_coverage(rng):
    hits = 0
    for _ in range(400):
        t = rng.random(3000) < 0.5
        y = rng.random(3000) < np.where(t, 0.07, 0.08)
        r = analyse.diff_in_means(y, t)
        hits += r["ci_low"] <= -0.01 <= r["ci_high"]
    assert 0.92 < hits / 400 < 0.98


def test_peeking_inflates_false_positives():
    r = sequential.peeking_false_positive_rate(sims=800, days=30)
    assert r["fixed_horizon_fpr"] < 0.08
    assert r["peeking_fpr"] > 0.15


def test_psi_zero_for_same_distribution(rng):
    a = rng.normal(0, 1, 50_000)
    assert psi(a, rng.normal(0, 1, 50_000)) < 0.01
    assert psi(a, rng.normal(0.5, 1, 50_000)) > 0.1
