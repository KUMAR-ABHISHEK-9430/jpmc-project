"""Phase 4: A/B readout for the retention offer."""

import matplotlib.pyplot as plt
import numpy as np

from ..experiment import analyse, power, sequential
from ..plots import MUTED, SERIES, save
from ..warehouse import connect
from .common import REPORTS, load_cfg, write_json, write_table
from .frames import experiment_frame

OUT = REPORTS / "experiment"
P_PLAN, N_PLAN = 0.08, 15_500


def mde_plot(n_actual, path):
    n = np.linspace(2000, 40000, 200)
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ax.plot(n, 100 * power.mde(n, P_PLAN), color=SERIES[0])
    sims = [4000, 8000, 12000, 16000, 24000]
    ax.axvline(n_actual, color=MUTED, ls="--", lw=1)
    ax.text(n_actual * 1.03, 1.6, f"actual n/arm\n{n_actual:,}", fontsize=9, color="#666666")
    ax.set(
        xlabel="customers per arm", ylabel="MDE at 80% power (pp)", title="Minimum detectable effect, base 8%"
    )
    ax.set_ylim(0, 2.5)
    save(fig, path)
    return [
        {
            "n_per_arm": s,
            "mde_pp": 100 * power.mde(s, P_PLAN),
            "analytic_power_1pp": power.analytic_power(s, P_PLAN, 0.01),
            "simulated_power_1pp": power.simulated_power(s, P_PLAN, 0.01),
        }
        for s in sims
    ]


def ci_plot(rows, path):
    fig, ax = plt.subplots(figsize=(5.6, 2.6))
    for i, (name, r) in enumerate(rows.items()):
        ax.errorbar(
            100 * r["estimate"],
            i,
            xerr=[[100 * (r["estimate"] - r["ci_low"])], [100 * (r["ci_high"] - r["estimate"])]],
            fmt="o",
            color=SERIES[i % 3],
            capsize=4,
            ms=7,
        )
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(range(len(rows)), list(rows))
    ax.invert_yaxis()
    ax.set(xlabel="treatment − control, 3-month churn (pp)", title="Offer effect with 95% CI")
    save(fig, path)


def peeking_plot(res, path):
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    days = np.arange(1, len(res["fpr_by_day"]) + 1)
    ax.plot(days, 100 * res["fpr_by_day"], color=SERIES[1], label="stop at first p < 0.05")
    ax.axhline(5, color=MUTED, ls="--", lw=1, label="nominal 5%")
    ax.set(
        xlabel="days of daily peeking",
        ylabel="false-positive rate (%)",
        title="A/A test: peeking inflates errors",
    )
    ax.legend()
    save(fig, path)


def main():
    cfg = load_cfg()
    con = connect(read_only=True)
    df = experiment_frame(con, cfg)
    t = df["treated"].to_numpy()

    srm = analyse.srm(t.sum(), (~t).sum())
    raw = analyse.diff_in_means(df["churn_3m"], t)
    boot = analyse.bootstrap_ci(df["churn_3m"], t)
    cup = analyse.cuped(df["churn_3m"], df["logins_3m_avg"], t)
    cupac = analyse.cuped(df["churn_3m"], df["risk_score"], t)
    n_arm = int(min(t.sum(), (~t).sum()))

    guard = {
        "complaints": analyse.diff_in_means(df["complaints"], t),
        "acceptance_rate": float(df.loc[t, "accepted"].mean()),
        "offer_cost_gbp": float(df.loc[t, "accepted"].sum() * cfg["offer"]["cost_per_acceptor"]),
    }
    active = df.dropna(subset=["products_m20"])
    secondary = {
        "products_m20": analyse.diff_in_means(active["products_m20"], active["treated"]),
        "balance_m20": analyse.diff_in_means(
            active["balance_m20"].fillna(active["balance_m20"].median()), active["treated"]
        ),
    }
    bal = active.dropna(subset=["balance_m20", "balance_3m_avg"])
    secondary["balance_m20_cuped"] = analyse.cuped(bal["balance_m20"], bal["balance_3m_avg"], bal["treated"])
    secondary["balance_m20_raw"] = analyse.diff_in_means(bal["balance_m20"], bal["treated"])
    seg = {
        by: analyse.segment_table(df, "churn_3m", "treated", by)
        for by in ("income_band", "tenure_band", "risk_decile")
    }
    for by, tab in seg.items():
        write_table(tab, OUT / f"segments_{by}.csv")

    peek = sequential.peeking_false_positive_rate()
    power_table = mde_plot(n_arm, OUT / "mde_curve.png")
    write_table(__import__("pandas").DataFrame(power_table), OUT / "power_table.csv")
    ci_plot({"raw": raw, "CUPED (logins)": cup, "CUPAC (risk score)": cupac}, OUT / "ci_comparison.png")
    peeking_plot(peek, OUT / "peeking.png")

    width = lambda r: r["ci_high"] - r["ci_low"]  # noqa: E731
    write_json(
        {
            "srm": srm,
            "raw": raw,
            "bootstrap_ci": boot,
            "cuped_logins": cup,
            "cupac_risk": cupac,
            "ci_width_reduction": {
                "churn_cuped": 1 - width(cup) / width(raw),
                "churn_cupac": 1 - width(cupac) / width(raw),
                "balance_cuped": 1
                - width(secondary["balance_m20_cuped"]) / width(secondary["balance_m20_raw"]),
            },
            "power": {
                "planned_p": P_PLAN,
                "n_per_arm": n_arm,
                "mde_pp_at_80": 100 * power.mde(n_arm, P_PLAN),
                "power_at_observed_effect": float(
                    power.analytic_power(n_arm, raw["mean_control"], raw["estimate"])
                ),
            },
            "guardrails": guard,
            "secondary": secondary,
            "peeking": {k: v for k, v in peek.items() if k != "fpr_by_day"},
        },
        "experiment",
    )


if __name__ == "__main__":
    main()
