"""Customers, static traits and latent traits."""

import numpy as np
import pandas as pd

AGE_BANDS = np.array(["18-24", "25-34", "35-44", "45-54", "55-64", "65+"])
INCOME_BANDS = np.array(["low", "mid", "high"])
CHANNELS = np.array(["branch", "online", "app", "referral"])


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def segment(eng, ps_z):
    """Uplift segment from latent traits (hidden from the analyst)."""
    seg = np.full(eng.shape, "other", dtype=object)
    seg[(ps_z > 0.3) & (eng >= -1.2) & (eng <= 0.8)] = "persuadable"
    seg[eng > 0.8] = "sure_thing"
    seg[(eng < -1.2) & (ps_z >= -0.3)] = "lost_cause"
    seg[(eng < -0.5) & (ps_z < -0.3)] = "sleeping_dog"
    return seg


def make_population(cfg, rng):
    n = cfg["n_customers"]
    pop = cfg["population"]
    regions = np.array([f"R{i + 1}" for i in range(pop["n_regions"])])

    age = rng.choice(len(AGE_BANDS), n, p=[0.12, 0.22, 0.2, 0.18, 0.15, 0.13])
    inc_logit = -0.4 + 0.25 * np.minimum(age, 3) + rng.normal(0, 1, n)
    income = np.digitize(inc_logit, [-0.2, 1.0])
    channel = rng.choice(len(CHANNELS), n, p=[0.3, 0.3, 0.3, 0.1])
    region = rng.choice(len(regions), n)

    # latent traits
    eng = rng.normal(0, 1, n) + 0.15 * (channel == 2) - 0.1 * (age == 0)
    ps_z = rng.normal(0, 1, n) - 0.3 * (income - 1)

    existing = rng.random(n) < pop["existing_share"]
    tenure0 = np.minimum(rng.geometric(1 / 40, n), 180)
    join_month = np.where(existing, -tenure0, rng.integers(1, cfg["n_months"], n))

    return pd.DataFrame(
        {
            "customer_id": np.arange(1, n + 1),
            "age_band": AGE_BANDS[age],
            "income_band": INCOME_BANDS[income],
            "income_idx": income,
            "acq_channel": CHANNELS[channel],
            "region": regions[region],
            "join_month": join_month,
            "engagement": eng,
            "price_sens_z": ps_z,
            "price_sens": sigmoid(1.2 * ps_z),
            "segment": segment(eng, ps_z),
        }
    )
