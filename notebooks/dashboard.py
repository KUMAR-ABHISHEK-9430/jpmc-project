import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Retention Lab dashboard")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS

    def load(name):
        return json.loads((RESULTS / f"{name}.json").read_text())

    e, u, s = load("experiment"), load("uplift"), load("scorecard")
    return REPORTS, e, mo, pd, s, u


@app.cell
def _(e, mo, s, u):
    r = e["raw"]
    best = next(p for p in s["policy_true"] if p["policy"].startswith("uplift"))
    mo.hstack(
        [
            mo.stat(f"{100 * r['estimate']:.2f} pp", label="Offer effect on 3-month churn", caption=f"95% CI {100 * r['ci_low']:.2f} to {100 * r['ci_high']:.2f}"),
            mo.stat(f"{u['k_uplift']:.0%}", label="Best share to target", caption="ranked by predicted uplift"),
            mo.stat(f"£{best['net_profit']:,.0f}", label="Net profit at that budget", caption="scored on true effects"),
            mo.stat(f"£{s['uplift_vs_risk_same_budget_gbp']:,.0f}", label="Uplift vs risk targeting", caption="same budget"),
        ],
        widths="equal",
    )
    return


@app.cell
def _(mo):
    tab = mo.ui.tabs(
        {
            "Retention": mo.md(""),
            "A/B test": mo.md(""),
            "Targeting": mo.md(""),
        }
    )
    tab
    return (tab,)


@app.cell
def _(REPORTS, mo, tab):
    mo.stop(tab.value != "Retention")
    mo.hstack(
        [
            mo.image(REPORTS / "eda" / "cohort_retention.png", width=560),
            mo.vstack([mo.image(REPORTS / "eda" / "funnel.png", width=480), mo.image(REPORTS / "eda" / "monthly_churn.png", width=480)]),
        ]
    )
    return


@app.cell
def _(REPORTS, mo, tab):
    mo.stop(tab.value != "A/B test")
    mo.hstack(
        [
            mo.image(REPORTS / "experiment" / "ci_comparison.png", width=540),
            mo.image(REPORTS / "experiment" / "mde_curve.png", width=480),
        ]
    )
    return


@app.cell
def _(mo, tab):
    mo.stop(tab.value != "Targeting")
    budget = mo.ui.slider(5, 100, step=5, value=15, label="Share of customers targeted (%)")
    budget
    return (budget,)


@app.cell
def _(REPORTS, budget, mo, pd, tab):
    mo.stop(tab.value != "Targeting")
    d = REPORTS / "uplift"
    up = pd.read_csv(d / "profit_curve_estimated_uplift.csv").set_index("frac")
    rk = pd.read_csv(d / "profit_curve_estimated_churn_risk.csv").set_index("frac")
    f = round(budget.value / 100, 2)
    mo.vstack(
        [
            mo.hstack(
                [
                    mo.stat(f"£{up.loc[f, 'net_profit']:,.0f}", label="Uplift ranking (estimated)"),
                    mo.stat(f"£{rk.loc[f, 'net_profit']:,.0f}", label="Risk ranking (estimated)"),
                    mo.stat(f"{int(up.loc[f, 'targeted']):,}", label="Customers targeted"),
                ],
                widths="equal",
            ),
            mo.hstack([mo.image(d / "profit_vs_budget.png", width=520), mo.image(d / "qini.png", width=520)]),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
