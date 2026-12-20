"""Net profit of offer-targeting policies."""

import numpy as np
import pandas as pd

HORIZON_YEARS = 3


def clv_proxy(value_12m):
    return HORIZON_YEARS * np.clip(np.asarray(value_12m, float), 0, None)


def ipw_saves(y, t, e=0.5):
    """Per-customer unbiased estimate of churn reduction from a 50/50 randomised split."""
    y, t = np.asarray(y, float), np.asarray(t, bool)
    return y * (~t) / (1 - e) - y * t / e


def policy_curve(score, benefit, clv, cost_per_target, fracs):
    """Net profit when treating the top `frac` by score. `benefit` is per-customer churn reduction."""
    order = np.argsort(-np.asarray(score))
    gain = (np.asarray(benefit) * np.asarray(clv))[order]
    cum_gain = np.concatenate([[0], np.cumsum(gain)])
    n = len(order)
    rows = []
    for f in fracs:
        k = int(round(f * n))
        saves = np.asarray(benefit)[order][:k].sum()
        rows.append(
            {
                "frac": f,
                "targeted": k,
                "saves": saves,
                "value_saved": cum_gain[k],
                "cost": k * cost_per_target,
                "net_profit": cum_gain[k] - k * cost_per_target,
            }
        )
    return pd.DataFrame(rows)


def best_row(curve):
    return curve.loc[curve["net_profit"].idxmax()]
