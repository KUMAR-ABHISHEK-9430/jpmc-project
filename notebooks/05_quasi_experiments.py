import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS

    c = json.loads((RESULTS / "causal.json").read_text())
    D = REPORTS / "causal"
    return D, REPORTS, c, mo, pd


@app.cell
def _(D, c, mo):
    a, b = c["did"]["variant_a"], c["did"]["variant_b"]
    mo.vstack(
        [
            mo.md(
                f"""
                # 05: When you can't randomise

                ## Fee change in regions R1 and R2 (month 12): diff-in-diff

                Customer-month linear probability model with region and month fixed effects, SE clustered by
                customer. Two versions of the world:

                - **Variant A**: the treated regions were trending like the rest. Leads are flat (joint
                  p = {a["pretrend_p"]:.2f}) and the 2x2 DiD gives **+{100 * a["did_2x2"]["estimate"]:.2f} pp** a month
                  (CI {100 * a["did_2x2"]["ci_low"]:.2f} to {100 * a["did_2x2"]["ci_high"]:.2f}).
                - **Variant B**: churn in the treated regions was already rising. The leads slope upward
                  (p = {b["pretrend_p"]:.1e}), and the 2x2 DiD says **+{100 * b["did_2x2"]["estimate"]:.2f} pp**,
                  which picks up the old trend as if it were the fee effect. Adding a treated-group linear trend gives
                  +{100 * b["did_with_trend"]["estimate"]:.2f} pp, but that only works because the trend here happens to
                  be linear. In practice I would look for a better control group, try synthetic control, or argue for
                  a holdout region next time.
                """
            ),
            mo.image(D / "event_study.png", width=820),
        ]
    )


@app.cell
def _(D, c, mo, pd):
    m = c["matching"]
    mo.vstack(
        [
            mo.md(
                f"""
                ## RM campaign (month 15): propensity matching and IPW

                Relationship managers called {m["n_called"]:,} customers they thought were at risk. The naive
                comparison says calls **raise** churn by {100 * m["naive"]:.1f} pp, because RMs picked people who were
                already leaving.

                After trimming propensities outside 0.01 to 0.99 ({m["trimmed_share"]:.0%} of the pool, almost all
                very low-risk non-called customers) and balancing on observables (max |SMD|
                {m["max_abs_smd_before"]:.2f} → {m["max_abs_smd_matched"]:.2f} matched, {m["max_abs_smd_ipw"]:.2f} IPW):

                - 1:1 matching: **{100 * m["att_matching"]:.2f} pp**
                - IPW: **{100 * m["att_ipw"]:.2f} pp** (bootstrap CI {100 * m["att_ipw_ci_boot"][0]:.2f} to {100 * m["att_ipw_ci_boot"][1]:.2f})

                The sign flips to a benefit, but RMs also chose on things the data doesn't show. The E-value is
                **{m["e_value"]:.2f}**: an unmeasured factor linked to both the call and churn by a risk ratio of
                about {m["e_value"]:.1f} could explain the effect away. That is not a strong confounder, so I would
                treat this as "probably helps, size unknown" and push for a randomised holdout of the call list.
                """
            ),
            mo.image(D / "propensity_overlap.png", width=520),
            pd.read_csv(D / "balance_smd.csv"),
        ]
    )


@app.cell
def _(REPORTS, mo):
    mo.vstack(
        [
            mo.md(
                """
                ## Scorecard: every estimate against the truth

                The simulator saved the true effects, and only this final step reads them.
                """
            ),
            mo.md((REPORTS / "scorecard.md").read_text()),
            mo.image(REPORTS / "uplift" / "profit_vs_budget_true.png", width=560),
        ]
    )


if __name__ == "__main__":
    app.run()
