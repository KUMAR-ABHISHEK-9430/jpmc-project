"""Ground-truth effects from potential-outcome runs. Analysis code never reads these."""

import json

import numpy as np
import pandas as pd

from .engine import NOT_CHURNED


def churned_in(close, start, window):
    return (close >= start) & (close < start + window)


def region_month_rate(close, pop, months, treated):
    """Monthly churn rate of the treated regions, per month."""
    join = pop["join_month"].to_numpy()
    out = []
    for m in months:
        active = (join <= m) & (close >= m) & treated
        out.append(((close == m) & active).sum() / active.sum())
    return np.array(out)


def did_truth(cfg, pop, close_fee, close_nofee):
    f = cfg["fee_change"]
    treated = pop["region"].isin(cfg["population"]["treated_regions"]).to_numpy()
    post = list(range(f["month"], f["month"] + 3))
    diff = region_month_rate(close_fee, pop, post, treated) - region_month_rate(
        close_nofee, pop, post, treated
    )
    return float(diff.mean())


def build(cfg, pop, runs):
    o, c = cfg["offer"], cfg["campaign"]
    fac = runs["factual"]
    off = fac["offer"]
    el, enr = off["eligible"], off["enrolled"]
    y1 = churned_in(runs["offer_all"]["close"], o["month"], o["window"])
    y0 = churned_in(runs["offer_none"]["close"], o["month"], o["window"])
    ite = y1.astype(int) - y0.astype(int)
    seg = pop["segment"].to_numpy()

    called = fac["called"]
    existing = called & (pop["join_month"].to_numpy() < c["month"])
    yc1 = churned_in(fac["close"], c["month"], c["window"])
    yc0 = churned_in(runs["no_campaign"]["close"], c["month"], c["window"])

    comp1 = runs["offer_all"]["offer_complaints"]
    comp0 = runs["offer_none"]["offer_complaints"]

    effects = {
        "offer": {
            "outcome": f"churn in months {o['month']}-{o['month'] + o['window'] - 1}",
            "ate_eligible": float(ite[el].mean()),
            "ate_enrolled": float(ite[enr].mean()),
            "baseline_enrolled": float(y0[enr].mean()),
            "cate_enrolled": {g: float(ite[enr & (seg == g)].mean()) for g in np.unique(seg)},
            "segment_share_enrolled": {
                g: float((enr & (seg == g)).sum() / enr.sum()) for g in np.unique(seg)
            },
            "complaints_ate_enrolled": float((comp1 - comp0)[enr].mean()),
        },
        "campaign": {
            "outcome": f"churn in months {c['month']}-{c['month'] + c['window'] - 1}",
            "att": float((yc1.astype(int) - yc0.astype(int))[called].mean()),
            "n_called": int(called.sum()),
            # customers on book before the campaign month, i.e. the ones with a pre-period snapshot
            "att_existing": float((yc1.astype(int) - yc0.astype(int))[existing].mean()),
        },
        "fee_change": {
            "outcome": "monthly churn rate, treated regions, first 3 post months",
            "did_variant_a": did_truth(cfg, pop, fac["close"], runs["no_fee"]["close"]),
            "did_variant_b": did_truth(cfg, pop, runs["b_factual"]["close"], runs["b_no_fee"]["close"]),
        },
    }
    cust = pd.DataFrame(
        {
            "customer_id": pop["customer_id"],
            "engagement": pop["engagement"],
            "price_sens": pop["price_sens"],
            "segment": seg,
            "offer_eligible": el,
            "offer_y1": y1,
            "offer_y0": y0,
            "offer_ite": ite,
            "campaign_y1": yc1,
            "campaign_y0": yc0,
        }
    )
    return effects, cust


def write(effects, cust, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "effects.json").write_text(json.dumps(effects, indent=2))
    cust.to_parquet(out_dir / "customer_truth.parquet", index=False)


__all__ = ["build", "write", "NOT_CHURNED"]
