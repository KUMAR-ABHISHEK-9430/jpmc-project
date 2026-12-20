"""Diff-in-diff and event study on customer-month churn (linear probability model)."""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def panel(con, treated_regions, months, variant="a"):
    act, clo = ("stg_activity", "stg_closures") if variant == "a" else ("stg_activity_b", "stg_closures_b")
    regions = ", ".join(f"'{r}'" for r in treated_regions)
    return con.execute(
        f"""
        SELECT a.customer_id, a.month, c.region,
               (c.region IN ({regions}))::INT AS treated,
               coalesce(cl.close_month = a.month, FALSE)::INT AS churned
        FROM {act} a
        JOIN stg_customers c USING (customer_id)
        LEFT JOIN {clo} cl USING (customer_id)
        WHERE a.month BETWEEN {months[0]} AND {months[1]}
        ORDER BY a.month, a.customer_id
        """
    ).df()


def _fit(formula, df):
    return smf.ols(formula, df).fit(cov_type="cluster", cov_kwds={"groups": df["customer_id"]})


def did_2x2(df, event_month):
    df = df.assign(post=(df["month"] >= event_month).astype(int))
    df["treat_post"] = df["treated"] * df["post"]
    m = _fit("churned ~ treat_post + C(region) + C(month)", df)
    ci = m.conf_int().loc["treat_post"]
    return {"estimate": m.params["treat_post"], "se": m.bse["treat_post"], "ci_low": ci[0], "ci_high": ci[1]}


def event_study(df, event_month, ref=-1):
    rel = df["month"] - event_month
    names = []
    for k in sorted(rel.unique()):
        if k == ref:
            continue
        n = f"e_m{-k}" if k < 0 else f"e_p{k}"
        df[n] = ((rel == k) & (df["treated"] == 1)).astype(int)
        names.append((k, n))
    m = _fit("churned ~ " + " + ".join(n for _, n in names) + " + C(region) + C(month)", df)
    ci = m.conf_int()
    coefs = pd.DataFrame(
        [
            {"rel_month": k, "coef": m.params[n], "ci_low": ci.loc[n, 0], "ci_high": ci.loc[n, 1]}
            for k, n in names
        ]
    )
    coefs = pd.concat([coefs, pd.DataFrame([{"rel_month": ref, "coef": 0.0, "ci_low": 0.0, "ci_high": 0.0}])])
    leads = [n for k, n in names if k < ref]
    wald = m.wald_test(" , ".join(f"{n} = 0" for n in leads), scalar=True)
    return coefs.sort_values("rel_month").reset_index(drop=True), {
        "pretrend_F": float(wald.statistic),
        "pretrend_p": float(wald.pvalue),
    }


def did_with_trend(df, event_month):
    """Allow a treated-group linear trend fitted on the pre-period. Only valid if the trend is linear."""
    df = df.assign(post=(df["month"] >= event_month).astype(int))
    df["treat_post"] = df["treated"] * df["post"]
    df["treat_trend"] = df["treated"] * (df["month"] - event_month)
    m = _fit("churned ~ treat_post + treat_trend + C(region) + C(month)", df)
    ci = m.conf_int().loc["treat_post"]
    return {"estimate": m.params["treat_post"], "se": m.bse["treat_post"], "ci_low": ci[0], "ci_high": ci[1]}


def group_rates(df):
    return (
        df.groupby(["month", "treated"])["churned"]
        .mean()
        .unstack()
        .rename(columns={0: "control", 1: "treated"})
    )


__all__ = ["panel", "did_2x2", "event_study", "did_with_trend", "group_rates", "np"]
