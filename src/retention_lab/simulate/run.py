"""Run all scenarios and write raw tables plus the truth file.

Usage: python -m retention_lab.simulate.run [--config configs/sim.yaml] [--n N] [--out data]
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import truth
from .engine import NOT_CHURNED, Scenario, run
from .population import make_population


def month_start(cfg, m):
    return pd.Timestamp(cfg["start_date"]) + pd.DateOffset(months=int(m))


def month_dates(cfg, months):
    base = pd.Timestamp(cfg["start_date"])
    months = np.asarray(months)
    return pd.to_datetime(
        {
            "year": base.year + (base.month - 1 + months) // 12,
            "month": (base.month - 1 + months) % 12 + 1,
            "day": 1,
        }
    )


def simulate(cfg):
    pop = make_population(cfg, np.random.default_rng([cfg["seed"], 99]))
    n = len(pop)
    runs = {"factual": run(cfg, pop, Scenario(record=True))}
    fac = runs["factual"]
    elig = fac["offer"]["eligible"]
    treated, called = fac["offer"]["treated"], fac["called"]
    runs["offer_all"] = run(cfg, pop, Scenario(campaign=called, offer=elig.copy()))
    runs["offer_none"] = run(cfg, pop, Scenario(campaign=called, offer=np.zeros(n, bool)))
    runs["no_campaign"] = run(cfg, pop, Scenario(campaign=np.zeros(n, bool), offer=treated))
    runs["no_fee"] = run(cfg, pop, Scenario(fee_on=False, campaign=called, offer=treated))
    runs["b_factual"] = run(cfg, pop, Scenario(pretrend=True, record=True))
    runs["b_no_fee"] = run(
        cfg, pop, Scenario(pretrend=True, fee_on=False, campaign=runs["b_factual"]["called"])
    )
    return pop, runs


def raw_tables(cfg, pop, fac, rng):
    q = cfg["quality"]
    n_days = rng.integers(0, 28, len(pop))
    customers = pd.DataFrame(
        {
            "customer_id": pop["customer_id"],
            "age_band": pop["age_band"],
            "income_band": pop["income_band"],
            "acq_channel": pop["acq_channel"],
            "region": pop["region"],
            "join_date": month_dates(cfg, pop["join_month"]) + pd.to_timedelta(n_days, "D"),
            "updated_at": pd.Timestamp(cfg["start_date"]) - pd.Timedelta(days=1),
        }
    )
    # stale duplicate records with an older updated_at and a wrong region
    stale = customers.sample(frac=0.003, random_state=1).copy()
    stale["updated_at"] -= pd.Timedelta(days=400)
    stale["region"] = "UNKNOWN"
    customers = pd.concat([customers, stale], ignore_index=True)

    act = fac["activity"]
    act.insert(1, "month_start", month_dates(cfg, act["month"]).values)
    act = act.drop(columns="month")
    nulls = rng.random(len(act)) < q["null_balance_rate"]
    act.loc[nulls, "balance"] = np.nan
    dups = act[rng.random(len(act)) < q["dup_rate"]]
    act = pd.concat([act, dups], ignore_index=True).sample(frac=1, random_state=2)

    close = fac["close"]
    gone = close != NOT_CHURNED
    closures = pd.DataFrame(
        {
            "customer_id": pop["customer_id"][gone].to_numpy(),
            "closed_date": month_dates(cfg, close[gone]) + pd.to_timedelta(n_days[gone], "D"),
            "reason": rng.choice(["moved_bank", "fees", "service", "other"], gone.sum()),
        }
    )
    fee = pd.DataFrame(
        [
            {
                "region": r,
                "month_start": month_start(cfg, m),
                "monthly_fee": cfg["fee_change"]["new_fee"]
                if r in cfg["population"]["treated_regions"] and m >= cfg["fee_change"]["month"]
                else cfg["fee_change"]["base_fee"],
            }
            for r in sorted(pop["region"].unique())
            for m in range(cfg["n_months"])
        ]
    )
    called = fac["called"]
    calls = pd.DataFrame(
        {
            "customer_id": pop["customer_id"][called].to_numpy(),
            "call_date": month_start(cfg, cfg["campaign"]["month"])
            + pd.to_timedelta(n_days[called] % 10, "D"),
        }
    )
    off = fac["offer"]
    enr = off["enrolled"]
    offers = pd.DataFrame(
        {
            "customer_id": pop["customer_id"][enr].to_numpy(),
            "assigned_date": month_start(cfg, cfg["offer"]["month"]),
            "arm": np.where(off["treated"][enr], "treatment", "control"),
            "accepted": off["accepted"][enr],
        }
    )
    return {
        "customers": customers,
        "monthly_activity": act,
        "account_closures": closures,
        "fee_schedule": fee,
        "campaign_calls": calls,
        "offer_assignment": offers,
    }


def variant_b_tables(cfg, pop, rb):
    act = rb["activity"][["customer_id", "month"]].copy()
    act.insert(1, "month_start", month_dates(cfg, act["month"]).values)
    close = rb["close"]
    gone = close != NOT_CHURNED
    closures = pd.DataFrame(
        {
            "customer_id": pop["customer_id"][gone].to_numpy(),
            "closed_date": month_dates(cfg, close[gone]),
        }
    )
    return {"activity_b": act.drop(columns="month"), "closures_b": closures}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/sim.yaml")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--out", default="data")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text())
    if a.n:
        cfg["n_customers"] = a.n

    pop, runs = simulate(cfg)
    out = Path(a.out)
    raw = out / "raw"
    (raw / "variant_b").mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng([cfg["seed"], 5])
    for name, df in raw_tables(cfg, pop, runs["factual"], rng).items():
        df.to_parquet(raw / f"{name}.parquet", index=False)
    for name, df in variant_b_tables(cfg, pop, runs["b_factual"]).items():
        df.to_parquet(raw / "variant_b" / f"{name}.parquet", index=False)

    effects, cust = truth.build(cfg, pop, runs)
    truth.write(effects, cust, out / "truth")
    print(f"wrote {raw} and {out / 'truth'}")


if __name__ == "__main__":
    main()
