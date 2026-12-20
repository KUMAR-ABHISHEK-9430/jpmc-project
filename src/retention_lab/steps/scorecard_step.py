"""Final step: score every estimate against the planted truth. The only code that reads data/truth."""

import json

import numpy as np
import pandas as pd

from ..economics import profit
from .common import DATA, REPORTS, load_cfg, read_json, write_json, write_table
from .uplift_step import FRACS, profit_plot

TRUTH = DATA / "truth"


def row(area, method, est, truth, ci=None):
    r = {"area": area, "method": method, "estimate": est, "truth": truth, "error": est - truth}
    r["ci_covers_truth"] = None if ci is None else bool(ci[0] <= truth <= ci[1])
    return r


def main():
    cfg = load_cfg()
    eff = json.loads((TRUTH / "effects.json").read_text())
    cust = pd.read_parquet(TRUTH / "customer_truth.parquet")
    exp, upl, cau = read_json("experiment"), read_json("uplift"), read_json("causal")

    rows = []
    ate = eff["offer"]["ate_enrolled"]
    for k, name in (
        ("raw", "A/B diff in means"),
        ("cuped_logins", "A/B + CUPED"),
        ("cupac_risk", "A/B + CUPAC"),
    ):
        r = exp[k]
        rows.append(row("offer ATE (churn, pp)", name, r["estimate"], ate, (r["ci_low"], r["ci_high"])))
    g = exp["guardrails"]["complaints"]
    rows.append(
        row(
            "offer complaints per customer",
            "A/B diff in means",
            g["estimate"],
            eff["offer"]["complaints_ate_enrolled"],
            (g["ci_low"], g["ci_high"]),
        )
    )

    fee = eff["fee_change"]
    for v in ("a", "b"):
        d = cau["did"][f"variant_{v}"]
        for k, name in (("did_2x2", "2x2 DiD"), ("did_with_trend", "DiD + group trend")):
            rows.append(
                row(
                    f"fee change, variant {v.upper()} (pp/month)",
                    name,
                    d[k]["estimate"],
                    fee[f"did_variant_{v}"],
                    (d[k]["ci_low"], d[k]["ci_high"]),
                )
            )

    m, att = cau["matching"], eff["campaign"]["att_existing"]
    rows.append(row("RM campaign ATT (pp)", "naive called vs not", m["naive"], att))
    rows.append(row("RM campaign ATT (pp)", "PS matching", m["att_matching"], att))
    rows.append(row("RM campaign ATT (pp)", "IPW", m["att_ipw"], att, m["att_ipw_ci_boot"]))
    card = pd.DataFrame(rows)
    pp = card["area"].str.contains("pp")
    for c in ("estimate", "truth", "error"):
        card.loc[pp, c] = 100 * card.loc[pp, c]
    write_table(card, REPORTS / "scorecard.csv", 3)

    # policies scored with true individual effects
    sc = pd.read_parquet(DATA / "uplift_scores.parquet").merge(cust, on="customer_id")
    benefit = -sc["offer_ite"].to_numpy()
    clv = profit.clv_proxy(sc["value_12m_proxy"])
    cpt = upl["cost_per_target"]
    true = {
        k: profit.policy_curve(sc[s], benefit, clv, cpt, FRACS)
        for k, s in (("uplift", "uplift_score"), ("churn risk", "risk_score"))
    }
    profit_plot(
        true,
        true["uplift"].iloc[-1]["net_profit"],
        REPORTS / "uplift" / "profit_vs_budget_true.png",
        "Profit vs budget, true effects",
    )

    def at(curve, f):
        return curve.set_index("frac").loc[f]

    ku, kr = upl["k_uplift"], upl["k_risk"]
    pol = pd.DataFrame(
        [
            {
                "policy": "target everyone",
                **at(true["uplift"], 1.0)[["targeted", "saves", "cost", "net_profit"]].to_dict(),
            },
            {
                "policy": f"churn risk, top {ku:.0%}",
                **at(true["churn risk"], ku)[["targeted", "saves", "cost", "net_profit"]].to_dict(),
            },
            {
                "policy": f"churn risk, top {kr:.0%}",
                **at(true["churn risk"], kr)[["targeted", "saves", "cost", "net_profit"]].to_dict(),
            },
            {
                "policy": f"uplift, top {ku:.0%}",
                **at(true["uplift"], ku)[["targeted", "saves", "cost", "net_profit"]].to_dict(),
            },
        ]
    )
    write_table(pol, REPORTS / "uplift" / "policy_comparison_true.csv", 1)

    # who each policy targets, by hidden segment
    n = int(round(ku * len(sc)))
    mix = pd.DataFrame(
        {
            "uplift": sc.nlargest(n, "uplift_score")["segment"].value_counts(normalize=True),
            "churn risk": sc.nlargest(n, "risk_score")["segment"].value_counts(normalize=True),
            "everyone": sc["segment"].value_counts(normalize=True),
        }
    ).fillna(0)
    write_table(mix.reset_index(names="segment"), REPORTS / "uplift" / "targeted_segment_mix.csv", 3)

    true_cate = eff["offer"]["cate_enrolled"]
    rank = sc.groupby("segment")["uplift_score"].mean().rename("mean_predicted_uplift").to_frame()
    rank["true_cate_churn_reduction"] = pd.Series({k: -v for k, v in true_cate.items()})
    write_table(rank.reset_index(), REPORTS / "uplift" / "predicted_vs_true_by_segment.csv", 4)

    write_json(
        {
            "scorecard": card.to_dict("records"),
            "policy_true": pol.to_dict("records"),
            "targeted_segment_mix": mix.to_dict(),
            "uplift_vs_risk_same_budget_gbp": float(pol.iloc[3]["net_profit"] - pol.iloc[1]["net_profit"]),
            "seed": cfg["seed"],
        },
        "scorecard",
    )
    lines = ["# Scorecard: estimates vs planted truth", "", "Percentage-point rows are shown in pp.", ""]
    lines.append(card.round(3).to_markdown(index=False))
    lines += ["", "## Targeting policies, true effects", "", pol.round(0).to_markdown(index=False)]
    lines += ["", "## Who gets targeted (share of hidden segment)", "", mix.round(3).to_markdown()]
    (REPORTS / "scorecard.md").write_text("\n".join(lines) + "\n")
    print(card.round(3).to_string(index=False))
    print(pol.round(0).to_string(index=False))
    print(mix.round(3))
    return np


if __name__ == "__main__":
    main()
