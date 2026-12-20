"""Phase 2 outputs: cohort heatmap, funnel, churn by segment."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from ..plots import SERIES, save
from ..warehouse import connect
from .common import REPORTS, write_json, write_table

OUT = REPORTS / "eda"
BLUES = LinearSegmentedColormap.from_list("blues", ["#eaf2fc", "#257de0", "#0b3d7a"])


def cohort_heatmap(con, path):
    df = con.execute("SELECT * FROM cohort_retention WHERE months_since_join <= 12").df()
    mat = df.pivot(index="cohort", columns="months_since_join", values="retention")
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    im = ax.imshow(100 * mat.values, cmap=BLUES, vmin=50, vmax=100, aspect="auto")
    ax.set_xticks(range(mat.shape[1]), mat.columns)
    ax.set_yticks(range(mat.shape[0]), [f"m{c}" for c in mat.index])
    ax.set(xlabel="months since join", ylabel="join month cohort", title="Cohort retention (%)")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8)
    save(fig, path)
    return mat


def funnel_plot(con, path):
    f = con.execute("SELECT * FROM engagement_funnel WHERE acq_channel IS NULL").df().iloc[0]
    steps = ["onboarded", "first_txn", "salary_credited", "two_plus_products", "active_12m"]
    labels = ["onboarded", "first transaction", "salary credited", "2+ products", "active at 12m"]
    vals = np.array([f[s] for s in steps], float)
    pct = vals / vals[0] * 100
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    ax.barh(range(len(steps)), pct, color=SERIES[0], height=0.6)
    for i, v in enumerate(pct):
        ax.text(v + 1, i, f"{v:.0f}%", va="center", fontsize=9)
    ax.set_yticks(range(len(steps)), labels)
    ax.invert_yaxis()
    ax.set(xlabel="% of onboarded customers", title="New-customer funnel (cumulative)", xlim=(0, 110))
    save(fig, path)
    return dict(zip(steps, vals.tolist(), strict=True))


CUTS = {
    "products": "n_products",
    "salary_last_3m": "salary_months_3m > 0",
    "tenure": "CASE WHEN tenure_months < 6 THEN '0-5m' WHEN tenure_months < 24 THEN '6-23m' ELSE '24m+' END",
    "income": "income_band",
    "channel": "acq_channel",
    "complaint_last_3m": "complaints_3m > 0",
}


def segment_cuts(con):
    out = {}
    for k, col in CUTS.items():
        t = con.execute(
            f"""SELECT {col} AS level, count(*) AS customer_months, avg(churn_next_3m::INT) AS churn_3m
                FROM customer_month WHERE month BETWEEN 3 AND 16 AND NOT churned_this_month
                GROUP BY 1 ORDER BY 1"""
        ).df()
        write_table(t, OUT / f"churn_by_{k}.csv")
        out[k] = dict(zip(t["level"].astype(str), t["churn_3m"], strict=True))
    return out


def monthly_churn(con, path):
    t = con.execute(
        "SELECT month, avg(churned_this_month::INT) AS churn FROM customer_month GROUP BY 1 ORDER BY 1"
    ).df()
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    ax.plot(t["month"], 100 * t["churn"], color=SERIES[0])
    ax.set(
        xlabel="month (0 = Jan 2025)", ylabel="monthly churn (%)", title="Monthly churn rate", ylim=(0, None)
    )
    save(fig, path)
    return t


def main():
    con = connect(read_only=True)
    mat = cohort_heatmap(con, OUT / "cohort_retention.png")
    funnel = funnel_plot(con, OUT / "funnel.png")
    cuts = segment_cuts(con)
    mc = monthly_churn(con, OUT / "monthly_churn.png")
    write_json(
        {
            "retention_3m_avg": float(mat[3].mean()),
            "retention_12m_avg": float(mat[12].dropna().mean()),
            "funnel": funnel,
            "churn_3m_by": cuts,
            "monthly_churn_mean": float(mc["churn"].mean()),
        },
        "eda",
    )


if __name__ == "__main__":
    main()
