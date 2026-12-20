"""Why peeking breaks a fixed-horizon test: an A/A simulation."""

import numpy as np
from scipy.stats import norm


def peeking_false_positive_rate(n_per_day=200, days=60, p=0.08, alpha=0.05, sims=2000, seed=0):
    """Share of A/A tests that look 'significant' at least once when checked daily."""
    rng = np.random.default_rng(seed)
    z_crit = norm.ppf(1 - alpha / 2)
    a = rng.binomial(n_per_day, p, (sims, days)).cumsum(axis=1)
    b = rng.binomial(n_per_day, p, (sims, days)).cumsum(axis=1)
    n = n_per_day * np.arange(1, days + 1)
    pa, pb = a / n, b / n
    pool = (pa + pb) / 2
    z = (pa - pb) / np.sqrt(2 * pool * (1 - pool) / n)
    sig = np.abs(z) > z_crit
    ever = np.maximum.accumulate(sig, axis=1).mean(axis=0)
    return {
        "fixed_horizon_fpr": float(sig[:, -1].mean()),
        "peeking_fpr": float(ever[-1]),
        "fpr_by_day": ever,
    }
