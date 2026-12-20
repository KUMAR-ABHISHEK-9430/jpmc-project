"""T-learner uplift models and Qini evaluation. Uplift here = predicted churn reduction."""

import lightgbm as lgb
import numpy as np
import pandas as pd

from ..features.build import CATEGORICAL
from .churn import logistic


class TLearner:
    def __init__(self, kind="logistic", cols=None, seed=0):
        self.kind, self.cols, self.seed = kind, cols, seed

    def _model(self):
        if self.kind == "logistic":
            num = [c for c in self.cols if c not in CATEGORICAL]
            cat = [c for c in self.cols if c in CATEGORICAL]
            return logistic(0.3, num, cat)
        return lgb.LGBMClassifier(
            n_estimators=300,
            learning_rate=0.03,
            num_leaves=8,
            min_child_samples=300,
            subsample=0.8,
            subsample_freq=1,
            reg_lambda=5.0,
            random_state=self.seed,
            verbose=-1,
        )

    def fit(self, X, y, t):
        t = np.asarray(t, bool)
        self.m1 = self._model().fit(X.loc[t, self.cols], y[t])
        self.m0 = self._model().fit(X.loc[~t, self.cols], y[~t])
        return self

    def predict(self, X):
        """Expected churn reduction from treating: p0 − p1."""
        p1 = self.m1.predict_proba(X[self.cols])[:, 1]
        p0 = self.m0.predict_proba(X[self.cols])[:, 1]
        return p0 - p1


def qini_curve(score, y, t, points=50):
    """Cumulative incremental saves when targeting by descending score."""
    d = pd.DataFrame({"s": score, "y": np.asarray(y), "t": np.asarray(t, bool)})
    d = d.sort_values("s", ascending=False).reset_index(drop=True)
    nt, nc = d["t"].cumsum(), (~d["t"]).cumsum()
    yt, yc = (d["y"] * d["t"]).cumsum(), (d["y"] * ~d["t"]).cumsum()
    q = yc * nt / nc.replace(0, np.nan) - yt
    q = q.fillna(0)
    idx = np.unique(np.linspace(0, len(d) - 1, points + 1).astype(int))
    return pd.DataFrame({"frac": (idx + 1) / len(d), "qini": q.iloc[idx].to_numpy()})


def auuc(score, y, t):
    """Area between the Qini curve and the random-targeting line, per customer."""
    c = qini_curve(score, y, t, points=200)
    rand = c["frac"] * c["qini"].iloc[-1]
    return float(np.trapezoid(c["qini"] - rand, c["frac"]) / len(score))
