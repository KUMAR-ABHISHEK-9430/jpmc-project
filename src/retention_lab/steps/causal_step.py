"""Phase 6: diff-in-diff for the fee change, matching and IPW for the RM campaign."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..causal import did, matching
from ..features.build import CATEGORICAL, NUMERIC, snapshots
from ..plots import MUTED, SERIES, save
from ..warehouse import connect
from .common import REPORTS, load_cfg, write_json, write_table

OUT = REPORTS / "causal"
WINDOW = (3, 14)


def event_plot(studies, path):
    fig, axes = plt.subplots(1, len(studies), figsize=(10, 3.6), sharey=True)
    for ax, (name, es), col in zip(axes, studies.items(), SERIES, strict=False):
        ax.errorbar(
            es["rel_month"],
            100 * es["coef"],
            yerr=[100 * (es["coef"] - es["ci_low"]), 100 * (es["ci_high"] - es["coef"])],
            fmt="o",
            color=col,
            capsize=3,
            ms=5,
        )
        ax.axhline(0, color=MUTED, lw=1)
        ax.axvline(-0.5, color=MUTED, lw=1, ls="--")
        ax.set(title=name, xlabel="months relative to fee change")
    axes[0].set_ylabel("effect on monthly churn (pp)")
    save(fig, path)


def overlap_plot(ps, t, path):
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    bins = np.linspace(0, 1, 41)
    ax.hist(ps[~t], bins, density=True, alpha=0.6, color=SERIES[0], label="not called")
    ax.hist(ps[t], bins, density=True, alpha=0.6, color=SERIES[1], label="called")
    ax.set(xlabel="propensity to be called", ylabel="density", title="Propensity overlap")
    ax.legend()
    save(fig, path)


def run_did(con, cfg):
    f = cfg["fee_change"]
    regions = cfg["population"]["treated_regions"]
    out, studies = {}, {}
    for v, label in (("a", "Variant A: parallel trends"), ("b", "Variant B: pre-existing trend")):
        df = did.panel(con, regions, WINDOW, v)
        rates = did.group_rates(df)
        write_table(rates.reset_index(), OUT / f"did_rates_{v}.csv", 5)
        es, pre = did.event_study(df.copy(), f["month"])
        write_table(es, OUT / f"event_study_{v}.csv", 5)
        studies[label] = es
        out[f"variant_{v}"] = {
            "did_2x2": did.did_2x2(df, f["month"]),
            "did_with_trend": did.did_with_trend(df, f["month"]),
            **pre,
        }
    event_plot(studies, OUT / "event_study.png")
    return out


def run_matching(con, cfg):
    c = cfg["campaign"]
    m0, m1 = c["month"], c["month"] + c["window"] - 1
    df = snapshots(con, (m0 - 1, m0 - 1))
    calls = con.execute("SELECT customer_id FROM stg_campaign_calls").df()
    df["treated"] = df["customer_id"].isin(calls["customer_id"]).astype(int)
    df["y"] = df["close_month"].fillna(10_000).between(m0, m1).astype(int)
    t = df["treated"].to_numpy().astype(bool)
    y = df["y"].to_numpy()

    num = [x for x in NUMERIC if x != "fee_level"]
    ps = matching.propensity(df, num, CATEGORICAL)
    overlap_plot(ps, t, OUT / "propensity_overlap.png")
    keep = (ps > 0.01) & (ps < 0.99)
    d, ps_k, t_k, y_k = df[keep].reset_index(drop=True), ps[keep], t[keep], y[keep]

    w_nn, match_rate = matching.nn_match(ps_k, t_k)
    w_ipw = matching.ipw_att_weights(ps_k, t_k)
    bal = matching.balance_table(d, num, t_k, {"matched": w_nn, "ipw": w_ipw})
    write_table(bal, OUT / "balance_smd.csv")

    naive = y[t].mean() - y[~t].mean()
    att_nn, att_ipw = matching.att(y_k, t_k, w_nn), matching.att(y_k, t_k, w_ipw)

    def boot_ipw(idx):
        p = ps_k[idx]
        return matching.att(y_k[idx], t_k[idx], matching.ipw_att_weights(p, t_k[idx]))

    se_ipw, ci_ipw = matching.bootstrap(boot_ipw, len(y_k), reps=200)
    p1 = np.average(y_k[t_k], weights=w_ipw[t_k])
    rr = p1 / (p1 - att_ipw)
    return {
        "n_called": int(t.sum()),
        "n_pool": int((~t).sum()),
        "trimmed_share": float(1 - keep.mean()),
        "match_rate": match_rate,
        "naive": naive,
        "att_matching": att_nn,
        "att_ipw": att_ipw,
        "att_ipw_se_boot": se_ipw,
        "att_ipw_ci_boot": ci_ipw,
        "max_abs_smd_before": float(bal["smd_before"].abs().max()),
        "max_abs_smd_matched": float(bal["smd_matched"].abs().max()),
        "max_abs_smd_ipw": float(bal["smd_ipw"].abs().max()),
        "risk_ratio_ipw": rr,
        "e_value": matching.e_value(rr),
    }


def main():
    cfg = load_cfg()
    con = connect(read_only=True)
    res = {"did": run_did(con, cfg), "matching": run_matching(con, cfg)}
    write_json(res, "causal")
    return pd.Series(res)


if __name__ == "__main__":
    main()
