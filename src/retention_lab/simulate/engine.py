"""Month-by-month simulation with common random numbers.

Every run draws the same random numbers in the same order, so runs that differ
only in one intervention give each customer's potential outcomes.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import behaviour, churn, interventions

NOT_CHURNED = 10_000


@dataclass
class Scenario:
    fee_on: bool = True
    pretrend: bool = False
    campaign: object = "select"  # "select" or a fixed bool array
    offer: object = "assign"  # "assign" or a fixed bool array of treated
    record: bool = False


def _draws(rng, n):
    out = {k: rng.random(n) for k in ("card", "sav", "loan", "sal", "login", "txn", "comp", "churn", "ext")}
    out.update({k: rng.standard_normal(n) for k in ("eng", "spend", "bal")})
    return out


def run(cfg, pop, sc: Scenario):
    seed, n, T = cfg["seed"], len(pop), cfg["n_months"]
    s = behaviour.init_state(pop, np.random.default_rng([seed, 0]))
    join = pop["join_month"].to_numpy()
    treated_region = pop["region"].isin(cfg["population"]["treated_regions"]).to_numpy()
    seg_eff = interventions.offer_effect(cfg, pop["segment"].to_numpy())
    is_dog = (pop["segment"] == "sleeping_dog").to_numpy()
    camp, off = cfg["campaign"], cfg["offer"]

    close = np.full(n, NOT_CHURNED)
    called = np.zeros(n, bool) if isinstance(sc.campaign, str) else sc.campaign
    offer = {"treated": np.zeros(n, bool) if isinstance(sc.offer, str) else sc.offer}
    offer_complaints = np.zeros(n)
    rows = []

    for m in range(T):
        d = _draws(np.random.default_rng([seed, 1000 + m]), n)
        tenure = m - join
        active = (tenure >= 0) & (close == NOT_CHURNED)

        if m == camp["month"] and isinstance(sc.campaign, str):
            called = interventions.select_campaign(
                cfg, s, active, pop["engagement"].to_numpy(), np.random.default_rng([seed, 7])
            )
        if m == off["month"]:
            elig, enrol, treat, acc = interventions.assign_offer(
                cfg, s, active, tenure, np.random.default_rng([seed, 8])
            )
            offer.update(eligible=elig, enrolled=enrol, accepted=acc)
            if isinstance(sc.offer, str):
                offer["treated"] = treat

        in_offer = (off["month"] <= m < off["month"] + off["window"]) & offer["treated"]
        extra = off["complaint_bump_sleeping_dog"] * (in_offer & is_dog)
        s = behaviour.step(s, d, tenure, extra)
        if off["month"] <= m < off["month"] + off["window"]:
            offer_complaints += s["complaints"] * active

        fee = interventions.fee_level(cfg, treated_region, m, sc.fee_on)
        logit = churn.hazard_logit(cfg["hazard"], s, m, fee, tenure)
        if sc.pretrend:
            logit = logit + cfg["fee_change"]["pretrend_b"] * m * treated_region
        in_camp = (camp["month"] <= m < camp["month"] + camp["window"]) & called
        logit = logit + camp["effect"] * in_camp + seg_eff * in_offer

        p = 1 / (1 + np.exp(-logit))
        leaves = active & (d["churn"] < p)
        close[leaves] = m

        if sc.record:
            idx = np.flatnonzero(active)
            rows.append(
                pd.DataFrame(
                    {
                        "customer_id": idx + 1,
                        "month": m,
                        "logins": s["logins"][idx],
                        "txn_count": s["txn"][idx],
                        "card_spend": np.round(s["spend"][idx], 2),
                        "balance": np.round(s["balance"][idx], 2),
                        "salary_credited": s["salary"][idx].astype(bool),
                        "complaints": s["complaints"][idx],
                        "ext_transfers": s["ext_transfers"][idx],
                        "has_card": s["card"][idx].astype(bool),
                        "has_savings": s["savings"][idx].astype(bool),
                        "has_loan": s["loan"][idx].astype(bool),
                        "fee_level": fee[idx],
                    }
                )
            )

    return {
        "close": close,
        "called": called,
        "offer": offer,
        "offer_complaints": offer_complaints,
        "activity": pd.concat(rows, ignore_index=True) if sc.record else None,
    }
