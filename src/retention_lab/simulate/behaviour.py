"""Monthly behaviour: logins, spend, products, salary, balance, complaints."""

import numpy as np
from scipy.stats import poisson


def init_state(pop, rng):
    n = len(pop)
    eng = pop["engagement"].to_numpy()
    inc = pop["income_idx"].to_numpy()
    p_sal = 1 / (1 + np.exp(-(0.2 + 0.7 * eng + 0.4 * (inc - 1))))
    return {
        "eng": eng,
        "inc": inc,
        "price_sens": pop["price_sens"].to_numpy(),
        "ps_z": pop["price_sens_z"].to_numpy(),
        "ar": rng.normal(0, 0.5, n),
        "salary": (rng.random(n) < p_sal).astype(int),
        "card": (rng.random(n) < 0.45 + 0.1 * np.tanh(eng)).astype(int),
        "savings": (rng.random(n) < 0.3 + 0.1 * (inc - 1)).astype(int),
        "loan": (rng.random(n) < 0.12).astype(int),
        "bal_level": rng.normal(7.0 + 0.6 * inc, 0.8, n),
        "comp_hist": np.zeros((3, n)),
        "sal_hist": np.zeros((3, n)),
    }


def step(s, d, tenure, extra_complaint_rate):
    """Advance behaviour one month. `d` holds this month's random draws."""
    s["ar"] = 0.7 * s["ar"] + 0.5 * d["eng"]
    eng_t = s["eng"] + s["ar"]
    s["eng_t"] = eng_t

    new = tenure == 0
    young = tenure < 12
    adopt = np.where(young, 0.04, 0.008) * np.exp(0.4 * eng_t)
    for k, u, p0 in (("card", d["card"], 0.25), ("savings", d["sav"], 0.15), ("loan", d["loan"], 0.0)):
        has = s[k]
        has = np.where(has == 1, (u > 0.005).astype(int), (u < adopt).astype(int))
        s[k] = np.where(new, (u < p0).astype(int), has)

    on = 0.03 * np.exp(0.3 * eng_t) * np.where(young, 2.0, 1.0)
    off = 0.02 * np.exp(-0.3 * eng_t)
    sal = np.where(s["salary"] == 1, (d["sal"] > off).astype(int), (d["sal"] < on).astype(int))
    s["salary"] = np.where(new, (d["sal"] < 0.25).astype(int), sal)

    s["n_products"] = 1 + s["card"] + s["savings"] + s["loan"]
    s["logins"] = poisson.ppf(d["login"], np.exp(1.6 + 0.55 * eng_t)).astype(int)
    ramp = np.where(new, 0.3, 1.0)
    s["txn"] = poisson.ppf(d["txn"], ramp * np.exp(2.2 + 0.35 * eng_t + 0.4 * s["card"])).astype(int)
    s["spend"] = s["card"] * s["txn"] * np.exp(3.0 + 0.35 * s["inc"] + 0.4 * d["spend"])
    s["balance"] = np.exp(s["bal_level"] + 0.25 * d["bal"]) * (1 + 0.3 * s["salary"])

    # transfers out to other banks: a noisy, observable sign of price sensitivity
    s["ext_transfers"] = poisson.ppf(d["ext"], 0.5 * np.exp(0.7 * s["ps_z"] - 0.2 * eng_t)).astype(int)

    lam = 0.025 * np.exp(-0.35 * eng_t) + extra_complaint_rate
    s["complaints"] = poisson.ppf(d["comp"], lam).astype(int)
    s["comp_hist"] = np.vstack([s["comp_hist"][1:], s["complaints"]])
    s["complaints_3m"] = s["comp_hist"].sum(axis=0)
    s["sal_hist"] = np.vstack([s["sal_hist"][1:], s["salary"]])
    return s
