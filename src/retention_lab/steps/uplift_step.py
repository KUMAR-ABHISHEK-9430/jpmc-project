"""Phase 5: uplift targeting and policy profit."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from ..economics import profit
from ..features.build import CATEGORICAL, NUMERIC
from ..models.uplift import TLearner, auuc, qini_curve
from ..plots import MUTED, SERIES, save
from ..warehouse import connect
from .common import DATA, REPORTS, load_cfg, write_json, write_table
from .frames import experiment_frame, score_month

OUT = REPORTS / "uplift"
COLS = NUMERIC + CATEGORICAL
FRACS = np.round(np.linspace(0.05, 1.0, 20), 2)


def uplift_frame(con, cfg):
    m = cfg["offer"]["month"] - 1
    df = experiment_frame(con, cfg)[["customer_id", "treated", "accepted", "churn_3m", "risk_score"]]
    snap = score_month(con, m)[["customer_id"] + COLS]
    val = con.execute(
        f"SELECT customer_id, value_12m_proxy FROM customer_value WHERE month = {m} ORDER BY 1"
    ).df()
    return df.merge(snap, on="customer_id").merge(val, on="customer_id")


def cross_fit(df, kind, folds=4, seed=0):
    """Out-of-fold uplift predictions so every customer is scored by a model that never saw them."""
    out = np.zeros(len(df))
    strata = df["treated"].astype(int) * 2 + df["churn_3m"]
    for tr, te in StratifiedKFold(folds, shuffle=True, random_state=seed).split(df, strata):
        a = df.iloc[tr]
        m = TLearner(kind, COLS, seed).fit(a, a["churn_3m"].to_numpy(), a["treated"].to_numpy())
        out[te] = m.predict(df.iloc[te])
    return out


def qini_plot(curves, path):
    fig, ax = plt.subplots(figsize=(5.8, 4.0))
    for (name, c), col in zip(curves.items(), SERIES, strict=False):
        ax.plot(100 * c["frac"], c["qini"], color=col, label=name)
    last = next(iter(curves.values()))
    ax.plot([0, 100], [0, last["qini"].iloc[-1]], color=MUTED, ls="--", lw=1, label="random")
    ax.set(
        xlabel="% of test customers targeted",
        ylabel="incremental saves (Qini)",
        title="Qini curves, out-of-fold",
    )
    ax.legend()
    save(fig, path)


def profit_plot(curves, everyone, path, title="Profit vs budget, estimated (IPW)"):
    fig, ax = plt.subplots(figsize=(5.8, 4.0))
    for (name, c), col in zip(curves.items(), SERIES, strict=False):
        ax.plot(100 * c["frac"], c["net_profit"] / 1000, color=col, label=name)
        b = profit.best_row(c)
        ax.scatter(100 * b["frac"], b["net_profit"] / 1000, color=col, s=40, zorder=3)
    ax.axhline(0, color=MUTED, lw=1)
    ax.scatter(100, everyone / 1000, color="#191919", marker="s", s=30, zorder=3, label="target everyone")
    ax.set(xlabel="% of customers targeted (budget)", ylabel="net profit (£k)", title=title)
    ax.legend()
    save(fig, path)


def main():
    cfg = load_cfg()
    con = connect(read_only=True)
    df = uplift_frame(con, cfg)
    y, t = df["churn_3m"].to_numpy(), df["treated"].to_numpy()

    preds = {k: cross_fit(df, k) for k in ("logistic", "lightgbm")}
    auucs = {f"uplift ({k})": auuc(p, y, t) for k, p in preds.items()}
    auucs["churn risk"] = auuc(df["risk_score"], y, t)
    best = max(preds, key=lambda k: auucs[f"uplift ({k})"])
    df["uplift_score"] = preds[best]

    accept = df.loc[t, "accepted"].mean()
    cost_per_target = cfg["offer"]["cost_per_acceptor"] * accept
    clv = profit.clv_proxy(df["value_12m_proxy"])
    est_benefit = profit.ipw_saves(y, t)
    scores = {"uplift": df["uplift_score"], "churn risk": df["risk_score"]}

    est = {k: profit.policy_curve(s, est_benefit, clv, cost_per_target, FRACS) for k, s in scores.items()}
    for k, c in est.items():
        write_table(c, OUT / f"profit_curve_estimated_{k.replace(' ', '_')}.csv")

    profit_plot(est, est["uplift"].iloc[-1]["net_profit"], OUT / "profit_vs_budget.png")
    qini = {
        f"uplift ({best})": qini_curve(df["uplift_score"], y, t),
        "churn risk": qini_curve(df["risk_score"], y, t),
    }
    qini_plot(qini, OUT / "qini.png")

    # pick budgets from the estimated curves only; truth is applied in the scorecard
    k_uplift = float(profit.best_row(est["uplift"])["frac"])
    k_risk = float(profit.best_row(est["churn risk"])["frac"])
    policy = pd.DataFrame(
        [
            {
                "policy": "target everyone",
                "frac": 1.0,
                **est["uplift"].iloc[-1][["targeted", "saves", "cost", "net_profit"]].to_dict(),
            },
            {
                "policy": "top-k by churn risk (same budget)",
                "frac": k_uplift,
                **est["churn risk"]
                .set_index("frac")
                .loc[k_uplift][["targeted", "saves", "cost", "net_profit"]]
                .to_dict(),
            },
            {
                "policy": "top-k by churn risk (its best k)",
                "frac": k_risk,
                **est["churn risk"]
                .set_index("frac")
                .loc[k_risk][["targeted", "saves", "cost", "net_profit"]]
                .to_dict(),
            },
            {
                "policy": "top-k by uplift",
                "frac": k_uplift,
                **est["uplift"]
                .set_index("frac")
                .loc[k_uplift][["targeted", "saves", "cost", "net_profit"]]
                .to_dict(),
            },
        ]
    )
    write_table(policy, OUT / "policy_comparison_estimated.csv", 2)
    df[["customer_id", "treated", "uplift_score", "risk_score", "value_12m_proxy"]].to_parquet(
        DATA / "uplift_scores.parquet", index=False
    )
    write_json(
        {
            "n": len(df),
            "auuc": auucs,
            "chosen_learner": best,
            "acceptance_rate": accept,
            "cost_per_target": cost_per_target,
            "k_uplift": k_uplift,
            "k_risk": k_risk,
            "policy_estimated": policy.to_dict("records"),
        },
        "uplift",
    )


if __name__ == "__main__":
    main()
