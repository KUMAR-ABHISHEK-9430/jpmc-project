import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS

    u = json.loads((RESULTS / "uplift.json").read_text())
    D = REPORTS / "uplift"
    return D, mo, pd, u


@app.cell
def _(mo, u):
    a = u["auuc"]
    mo.md(
        f"""
        # 04: Who should get the offer?

        Churn risk answers "who will leave?". Targeting needs "who will **stay because of** the offer?".
        Those are different people. I used the randomised test data to fit a **T-learner**: one churn
        model on treated customers, one on control, and uplift = p(churn | control) − p(churn | treated).
        Every customer is scored out-of-fold (4 folds), so no model scores a customer it trained on.

        | ranking | AUUC (higher is better) |
        |---|---|
        | uplift, logistic T-learner | {a["uplift (logistic)"]:.4f} |
        | uplift, LightGBM T-learner | {a["uplift (lightgbm)"]:.4f} |
        | churn risk score | {a["churn risk"]:.4f} |

        The logistic T-learner wins again ({u["chosen_learner"]}). Ranking by churn risk is barely better
        than random at finding responders.
        """
    )


@app.cell
def _(D, mo):
    mo.image(D / "qini.png", width=560)


@app.cell
def _(mo, u):
    mo.md(
        f"""
        ## Profit

        A saved customer is worth 3 years of the value proxy. The offer costs £20 per acceptor and
        {u["acceptance_rate"]:.0%} accept, so about **£{u["cost_per_target"]:.2f} per targeted customer**.
        Customers the offer pushes out count as negative saves. Saves are estimated with inverse-probability
        weights from the random split.
        """
    )


@app.cell
def _(D, mo, pd):
    mo.vstack(
        [
            mo.image(D / "profit_vs_budget.png", width=560),
            pd.read_csv(D / "policy_comparison_estimated.csv"),
        ]
    )


@app.cell
def _(mo):
    budget = mo.ui.slider(5, 100, step=5, value=15, label="Share of customers targeted (%)")
    budget
    return (budget,)


@app.cell
def _(D, budget, mo, pd):
    up = pd.read_csv(D / "profit_curve_estimated_uplift.csv").set_index("frac")
    rk = pd.read_csv(D / "profit_curve_estimated_churn_risk.csv").set_index("frac")
    f = round(budget.value / 100, 2)
    mo.md(
        f"""
        At **{budget.value}%** targeted: uplift ranking nets **£{up.loc[f, "net_profit"]:,.0f}**,
        risk ranking nets **£{rk.loc[f, "net_profit"]:,.0f}** (estimated).
        """
    )


@app.cell
def _(mo, u):
    mo.md(
        f"""
        ## Takeaway

        Offering it to everyone loses money. Targeting the riskiest customers loses money too, because that
        group is full of customers who would leave anyway and customers the offer annoys into leaving.
        Targeting the top **{u["k_uplift"]:.0%}** by predicted uplift is the only policy that pays. The
        scorecard (notebook 05) checks this against the true effects.
        """
    )


if __name__ == "__main__":
    app.run()
