"""Sample size, MDE and simulated power for a two-proportion test."""

import numpy as np
from scipy.stats import norm


def n_per_arm(p, delta, alpha=0.05, power=0.8):
    """n per arm ≈ 2·(z₁₋α/₂ + z₁₋β)²·p(1−p) / δ²."""
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return int(np.ceil(2 * z**2 * p * (1 - p) / delta**2))


def mde(n, p, alpha=0.05, power=0.8):
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return z * np.sqrt(2 * p * (1 - p) / n)


def analytic_power(n, p, delta, alpha=0.05):
    se = np.sqrt(2 * p * (1 - p) / n)
    return norm.cdf(abs(delta) / se - norm.ppf(1 - alpha / 2))


def simulated_power(n, p, delta, alpha=0.05, reps=4000, seed=0):
    rng = np.random.default_rng(seed)
    c = rng.binomial(n, p, reps) / n
    t = rng.binomial(n, p - delta, reps) / n
    pool = (c + t) / 2
    z = (c - t) / np.sqrt(2 * pool * (1 - pool) / n)
    return float(np.mean(np.abs(z) > norm.ppf(1 - alpha / 2)))
