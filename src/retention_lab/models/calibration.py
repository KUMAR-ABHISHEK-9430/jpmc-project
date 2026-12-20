"""Reliability curves and post-hoc calibration."""

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression


def reliability(y, p, bins=10):
    d = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(p)})
    d["bin"] = pd.qcut(d["p"], bins, labels=False, duplicates="drop")
    return (
        d.groupby("bin").agg(mean_pred=("p", "mean"), observed=("y", "mean"), n=("y", "size")).reset_index()
    )


def ece(y, p, bins=10):
    r = reliability(y, p, bins)
    return float(np.sum(r["n"] * (r["mean_pred"] - r["observed"]).abs()) / r["n"].sum())


class Platt:
    def fit(self, p, y):
        self.m = LogisticRegression().fit(_logit(p)[:, None], y)
        return self

    def predict(self, p):
        return self.m.predict_proba(_logit(p)[:, None])[:, 1]


class Isotonic:
    def fit(self, p, y):
        self.m = IsotonicRegression(out_of_bounds="clip", y_min=1e-4, y_max=1 - 1e-4).fit(p, y)
        return self

    def predict(self, p):
        return self.m.predict(p)


def _logit(p):
    p = np.clip(np.asarray(p), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))
