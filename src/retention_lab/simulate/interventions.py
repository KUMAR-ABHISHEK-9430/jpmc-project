"""Planted interventions: fee change, RM campaign, randomised retention offer."""

import numpy as np

from .population import sigmoid


def fee_level(cfg, treated_region, month, fee_on):
    f = cfg["fee_change"]
    post = fee_on and month >= f["month"]
    return np.where(treated_region & post, f["new_fee"], f["base_fee"])


def select_campaign(cfg, s, active, eng_static, rng):
    """RMs call customers who look at risk, partly on a trait we never observe."""
    c = cfg["campaign"]
    obs = (
        -0.5 * np.log1p(s["logins"])
        + 0.8 * (s["complaints_3m"] > 0)
        + 0.6 * (1 - s["salary"])
        - 0.3 * (s["n_products"] - 1)
    )
    obs = (obs - obs[active].mean()) / obs[active].std()
    p = sigmoid(c["intercept"] + c["observed_risk_weight"] * obs - c["hidden_weight"] * eng_static)
    return active & (rng.random(len(p)) < p)


def assign_offer(cfg, s, active, tenure, rng):
    """Eligible: on book 6+ months, no salary credit in the last 3 months."""
    o = cfg["offer"]
    eligible = active & (tenure >= o["min_tenure"]) & (s["sal_hist"].sum(axis=0) == 0)
    u_enrol, u_arm, u_acc = rng.random((3, len(eligible)))
    enrolled = eligible & (u_enrol < o["sample_frac"])
    treated = enrolled & (u_arm < 0.5)
    accepted = treated & (u_acc < o["accept_rate"])
    return eligible, enrolled, treated, accepted


def offer_effect(cfg, segments):
    eff = cfg["offer"]["segment_effects"]
    return np.array([eff[x] for x in segments])
