"""A/B readout: SRM, difference in means, bootstrap, CUPED."""

import numpy as np
import pandas as pd
from scipy.stats import chisquare, norm


def srm(n_t, n_c, share_t=0.5):
    total = n_t + n_c
    stat, p = chisquare([n_t, n_c], [total * share_t, total * (1 - share_t)])
    return {"n_treatment": int(n_t), "n_control": int(n_c), "chi2": float(stat), "p_value": float(p)}


def diff_in_means(y, t, alpha=0.05):
    y, t = np.asarray(y, float), np.asarray(t, bool)
    yt, yc = y[t], y[~t]
    est = yt.mean() - yc.mean()
    se = np.sqrt(yt.var(ddof=1) / len(yt) + yc.var(ddof=1) / len(yc))
    z = norm.ppf(1 - alpha / 2)
    return {
        "mean_treatment": yt.mean(),
        "mean_control": yc.mean(),
        "estimate": est,
        "se": se,
        "ci_low": est - z * se,
        "ci_high": est + z * se,
        "p_value": 2 * norm.sf(abs(est / se)),
    }


def bootstrap_ci(y, t, reps=2000, alpha=0.05, seed=0):
    rng = np.random.default_rng(seed)
    y, t = np.asarray(y, float), np.asarray(t, bool)
    yt, yc = y[t], y[~t]
    d = [rng.choice(yt, len(yt)).mean() - rng.choice(yc, len(yc)).mean() for _ in range(reps)]
    return tuple(np.quantile(d, [alpha / 2, 1 - alpha / 2]))


def cuped(y, x, t, alpha=0.05):
    """Adjust y with pre-period covariate x: y − θ(x − x̄), θ = cov(y, x) / var(x)."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    theta = np.cov(y, x)[0, 1] / np.var(x, ddof=1)
    adj = y - theta * (x - x.mean())
    out = diff_in_means(adj, t, alpha)
    out["theta"] = theta
    out["variance_reduction"] = 1 - np.var(adj) / np.var(y)
    return out


def segment_table(df, y, t, by):
    rows = []
    for g, d in df.groupby(by, observed=True):
        r = diff_in_means(d[y], d[t])
        rows.append({by: g, "n": len(d), **{k: r[k] for k in ("estimate", "ci_low", "ci_high", "p_value")}})
    return pd.DataFrame(rows)
