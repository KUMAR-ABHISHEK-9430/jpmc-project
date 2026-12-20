import numpy as np
import pytest

from retention_lab.simulate.engine import NOT_CHURNED, Scenario, run
from retention_lab.simulate.population import make_population
from retention_lab.simulate.truth import churned_in

from .conftest import small_cfg


def _offer_check(cfg, n):
    c = small_cfg(cfg, n)
    pop = make_population(c, np.random.default_rng([c["seed"], 99]))
    fac = run(c, pop, Scenario())
    off = fac["offer"]
    r1 = run(c, pop, Scenario(campaign=fac["called"], offer=off["eligible"].copy()))
    r0 = run(c, pop, Scenario(campaign=fac["called"], offer=np.zeros(n, bool)))
    o = c["offer"]
    y = churned_in(fac["close"], o["month"], o["window"])
    ite = churned_in(r1["close"], o["month"], o["window"]).astype(int) - churned_in(
        r0["close"], o["month"], o["window"]
    )
    enr, t = off["enrolled"], off["treated"]
    naive = y[t].mean() - y[enr & ~t].mean()
    se = np.sqrt(y[t].var() / t.sum() + y[enr & ~t].var() / (enr & ~t).sum())
    return naive, ite[enr].mean(), se, fac, r0


def test_runs_are_deterministic(cfg):
    c = small_cfg(cfg, 3000)
    pop = make_population(c, np.random.default_rng([c["seed"], 99]))
    a, b = run(c, pop, Scenario()), run(c, pop, Scenario())
    assert np.array_equal(a["close"], b["close"])
    assert np.array_equal(a["offer"]["treated"], b["offer"]["treated"])


def test_counterfactual_matches_before_offer(cfg):
    _, _, _, fac, r0 = _offer_check(cfg, 5000)
    m = cfg["offer"]["month"]
    pre = (fac["close"] < m) | (r0["close"] < m)
    assert np.array_equal(fac["close"][pre], r0["close"][pre])


def test_churned_customers_stay_closed(cfg):
    c = small_cfg(cfg, 3000)
    pop = make_population(c, np.random.default_rng([c["seed"], 99]))
    r = run(c, pop, Scenario(record=True))
    act = r["activity"]
    close = r["close"][act["customer_id"] - 1]
    assert (act["month"] <= close).all()
    assert (r["close"] == NOT_CHURNED).any()


def test_offer_effect_recovered(cfg):
    naive, truth, se, *_ = _offer_check(cfg, 60_000)
    assert abs(naive - truth) < 4 * se


@pytest.mark.slow
def test_offer_effect_recovered_large_n(cfg):
    naive, truth, se, *_ = _offer_check(cfg, 2_000_000)
    assert abs(naive - truth) < 0.003
