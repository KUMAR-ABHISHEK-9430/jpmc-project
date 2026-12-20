"""Propensity scores, nearest-neighbour matching, IPW, balance and E-values."""

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

from ..models.churn import logistic


def propensity(df, num, cat, treat="treated"):
    m = logistic(1.0, num, cat).fit(df[num + cat], df[treat])
    return m.predict_proba(df[num + cat])[:, 1]


def smd(x, t, w=None):
    x, t = np.asarray(x, float), np.asarray(t, bool)
    w = np.ones(len(x)) if w is None else np.asarray(w, float)
    m1 = np.average(x[t], weights=w[t])
    m0 = np.average(x[~t], weights=w[~t])
    v1 = np.average((x[t] - m1) ** 2, weights=w[t])
    v0 = np.average((x[~t] - m0) ** 2, weights=w[~t])
    return (m1 - m0) / np.sqrt((v1 + v0) / 2)


def balance_table(df, cols, t, weights=None):
    rows = []
    for c in cols:
        r = {"variable": c, "smd_before": smd(df[c], t)}
        for name, w in (weights or {}).items():
            r[f"smd_{name}"] = smd(df[c], t, w)
        rows.append(r)
    return pd.DataFrame(rows)


def nn_match(ps, t, caliper_sd=0.2):
    """1:1 nearest neighbour on logit propensity, with replacement. Returns matched-control weights."""
    t = np.asarray(t, bool)
    lp = np.log(ps / (1 - ps))
    cal = caliper_sd * lp.std()
    nn = NearestNeighbors(n_neighbors=1).fit(lp[~t, None])
    dist, idx = nn.kneighbors(lp[t, None])
    keep = dist[:, 0] <= cal
    ctrl_idx = np.flatnonzero(~t)[idx[keep, 0]]
    w = np.zeros(len(t))
    w[np.flatnonzero(t)[keep]] = 1
    np.add.at(w, ctrl_idx, 1)
    return w, float(keep.mean())


def att(y, t, w):
    y, t = np.asarray(y, float), np.asarray(t, bool)
    return np.average(y[t], weights=w[t]) - np.average(y[~t], weights=w[~t])


def ipw_att_weights(ps, t):
    t = np.asarray(t, bool)
    return np.where(t, 1.0, ps / (1 - ps))


def bootstrap(fn, n, reps=200, seed=0):
    rng = np.random.default_rng(seed)
    vals = [fn(rng.integers(0, n, n)) for _ in range(reps)]
    return float(np.std(vals)), tuple(np.quantile(vals, [0.025, 0.975]))


def e_value(rr):
    """Minimum confounder strength (risk-ratio scale) that could explain away the estimate."""
    rr = 1 / rr if rr < 1 else rr
    return float(rr + np.sqrt(rr * (rr - 1)))
