"""Churn models: logistic baseline vs LightGBM, plus evaluation helpers."""

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ..features.build import CATEGORICAL, LABEL, NUMERIC


def logistic(C=1.0, numeric=NUMERIC, categorical=CATEGORICAL):
    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), list(numeric)),
            ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), list(categorical)),
        ]
    )
    return Pipeline([("pre", pre), ("clf", LogisticRegression(C=C, max_iter=2000))])


def fit_logistic(train, cols=None, C=1.0):
    cols = cols or NUMERIC + CATEGORICAL
    num = [c for c in cols if c not in CATEGORICAL]
    cat = [c for c in cols if c in CATEGORICAL]
    m = logistic(C, num, cat)
    m.fit(train[cols], train[LABEL])
    m.cols_ = cols
    return m


def fit_lgbm(train, valid, cols=None, seed=0):
    cols = cols or NUMERIC + CATEGORICAL
    m = lgb.LGBMClassifier(
        n_estimators=2000,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=200,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        random_state=seed,
        verbose=-1,
    )
    m.fit(
        train[cols],
        train[LABEL],
        eval_X=(valid[cols],),
        eval_y=(valid[LABEL],),
        callbacks=[lgb.early_stopping(100, verbose=False)],
    )
    m.cols_ = cols
    return m


def predict(m, df):
    return m.predict_proba(df[m.cols_])[:, 1]


def scores(y, p):
    return {
        "roc_auc": roc_auc_score(y, p),
        "pr_auc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "base_rate": float(np.mean(y)),
    }


def decile_table(y, p):
    """Lift and cumulative capture by score decile (1 = highest risk)."""
    d = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(p)})
    d["decile"] = 10 - pd.qcut(d["p"].rank(method="first"), 10, labels=False)
    t = d.groupby("decile").agg(n=("y", "size"), churners=("y", "sum"), mean_score=("p", "mean"))
    t["churn_rate"] = t["churners"] / t["n"]
    t["lift"] = t["churn_rate"] / d["y"].mean()
    t["cum_capture"] = t["churners"].cumsum() / t["churners"].sum()
    return t.reset_index()


def odds_ratios(m):
    names = m.named_steps["pre"].get_feature_names_out()
    coef = m.named_steps["clf"].coef_[0]
    return (
        pd.DataFrame({"feature": names, "coef": coef, "odds_ratio_per_sd": np.exp(coef)})
        .sort_values("coef", key=abs, ascending=False)
        .reset_index(drop=True)
    )


def single_feature_auc(df, cols, threshold=0.9):
    """Too-good-to-be-true scan: AUC of each numeric feature on its own."""
    rows = []
    for c in cols:
        if c in CATEGORICAL:
            continue
        auc = roc_auc_score(df[LABEL], df[c].fillna(0))
        auc = max(auc, 1 - auc)
        rows.append({"feature": c, "auc": auc, "flag": auc > threshold})
    return pd.DataFrame(rows).sort_values("auc", ascending=False).reset_index(drop=True)


def drop_column_importance(train, valid, cols):
    """Valid AUC lost when each feature is removed from the logistic model."""
    base = roc_auc_score(valid[LABEL], predict(fit_logistic(train, cols), valid))
    out = []
    for c in cols:
        rest = [x for x in cols if x != c]
        auc = roc_auc_score(valid[LABEL], predict(fit_logistic(train, rest), valid))
        out.append({"feature": c, "auc_drop": base - auc})
    return pd.DataFrame(out).sort_values("auc_drop", ascending=False).reset_index(drop=True)


def coefficient_stability(df, windows, cols=None):
    """Fit the logistic model on rolling snapshot windows and stack the coefficients."""
    out = []
    for lo, hi in windows:
        m = fit_logistic(df[df["snapshot"].between(lo, hi)], cols)
        t = odds_ratios(m)[["feature", "coef"]]
        t["window"] = f"{lo}-{hi}"
        out.append(t)
    order = [f"{lo}-{hi}" for lo, hi in windows]
    return pd.concat(out).pivot(index="feature", columns="window", values="coef")[order]
