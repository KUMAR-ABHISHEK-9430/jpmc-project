"""Population stability index for scores and features."""

import numpy as np
import pandas as pd

PSI_WARN, PSI_ALERT = 0.1, 0.25


def psi(expected, actual, bins=10):
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, 1e-6, None), np.clip(a, 1e-6, None)
    return float(np.sum((a - e) * np.log(a / e)))


def status(v):
    return "stable" if v < PSI_WARN else ("watch" if v < PSI_ALERT else "alert")


def psi_report(train, test, cols):
    rows = [{"variable": c, "psi": psi(train[c], test[c])} for c in cols]
    out = pd.DataFrame(rows)
    out["status"] = out["psi"].map(status)
    return out.sort_values("psi", ascending=False).reset_index(drop=True)
