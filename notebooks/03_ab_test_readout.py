import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS

    e = json.loads((RESULTS / "experiment.json").read_text())
    D = REPORTS / "experiment"
    return D, e, mo, pd


@app.cell
def _(e, mo):
    s = e["srm"]
    mo.md(
        f"""
        # 03: Retention offer A/B readout

        The plan (`docs/test_plan_retention_offer.md`) was written before this readout: primary metric is
        3-month churn, fixed horizon, one look.

        ## 1. Sample ratio check

        {s["n_treatment"]:,} treatment vs {s["n_control"]:,} control. Chi-square p = **{s["p_value"]:.3f}**.
        The plan stops the readout only below p = 0.001, because with ~32k customers even small chance gaps
        give p-values under 0.05. A {abs(s["n_treatment"] - s["n_control"]) / (s["n_treatment"] + s["n_control"]):.1%}
        gap is not a sign of a broken split, but it is worth checking the assignment logs.
        """
    )


@app.cell
def _(D, e, mo):
    r, b, p = e["raw"], e["bootstrap_ci"], e["power"]
    mo.vstack(
        [
            mo.md(
                f"""
                ## 2. Primary metric

                | | churn |
                |---|---|
                | control | {r["mean_control"]:.2%} |
                | treatment | {r["mean_treatment"]:.2%} |
                | difference | **{100 * r["estimate"]:.2f} pp** |
                | 95% CI (normal) | {100 * r["ci_low"]:.2f} to {100 * r["ci_high"]:.2f} pp |
                | 95% CI (bootstrap) | {100 * b[0]:.2f} to {100 * b[1]:.2f} pp |
                | p-value | {r["p_value"]:.3f} |

                The offer cuts 3-month churn. With {p["n_per_arm"]:,} per arm the design could detect
                {p["mde_pp_at_80"]:.2f} pp at 80% power; the observed effect is close to that, so power at the
                observed effect is only {p["power_at_observed_effect"]:.0%}. A smaller true effect could easily
                have come back as "not significant".
                """
            ),
            mo.image(D / "mde_curve.png", width=520),
        ]
    )


@app.cell
def _(D, e, mo):
    w = e["ci_width_reduction"]
    mo.vstack(
        [
            mo.md(
                f"""
                ## 3. CUPED

                CUPED with pre-period logins narrows the churn CI by only **{w["churn_cuped"]:.1%}**, and using the
                churn model score (CUPAC) by **{w["churn_cupac"]:.1%}**. That is expected: churn is a rare binary
                event and no pre-period variable explains much of its variance. On a continuous metric with a strong
                pre-period analogue it is a different story: CUPED on month-20 balance narrows the CI by
                **{w["balance_cuped"]:.0%}**. CUPED is worth it when the covariate correlates strongly with the
                outcome, and it is not a free win on churn.
                """
            ),
            mo.image(D / "ci_comparison.png", width=560),
        ]
    )


@app.cell
def _(e, mo):
    g = e["guardrails"]
    c = g["complaints"]
    mo.md(
        f"""
        ## 4. Guardrails

        - **Complaints:** {c["mean_control"]:.3f} → {c["mean_treatment"]:.3f} per customer over 3 months
          (+{c["estimate"]:.3f}, 95% CI {c["ci_low"]:.3f} to {c["ci_high"]:.3f}). That is a real and significant
          rise of about {c["estimate"] / c["mean_control"]:.0%}. Something about the offer annoys a group of
          customers, which is worth looking into before rolling out.
        - **Cost:** {g["acceptance_rate"]:.0%} of treated customers accepted, costing £{g["offer_cost_gbp"]:,.0f}.
        """
    )


@app.cell
def _(D, mo, pd):
    mo.vstack(
        [
            mo.md(
                """
                ## 5. Segments (exploratory only)

                These are not tested hypotheses and nothing here is adjusted for multiple comparisons. They are
                ideas for the next test. The risk-decile cut is the interesting one: the effect does not grow
                steadily with churn risk, and every decile's CI is wide. Risk alone is a poor guide to who
                responds, which is the starting point for notebook 04.
                """
            ),
            pd.read_csv(D / "segments_risk_decile.csv"),
            pd.read_csv(D / "segments_income_band.csv"),
            pd.read_csv(D / "segments_tenure_band.csv"),
        ]
    )


@app.cell
def _(D, e, mo):
    pk = e["peeking"]
    mo.vstack(
        [
            mo.md(
                f"""
                ## 6. Why there was only one look

                In 2,000 simulated A/A tests checked daily for 60 days, stopping at the first p < 0.05 gives a
                false-positive rate of **{pk["peeking_fpr"]:.0%}**, against {pk["fixed_horizon_fpr"]:.0%} with one
                look at the end.
                """
            ),
            mo.image(D / "peeking.png", width=520),
        ]
    )


@app.cell
def _(mo):
    mo.md("""
    ## Recommendation

    The offer works on average, but a blanket roll-out also raises complaints and, as notebook 04 shows,
    loses money. Roll it out **only to the customers the uplift model ranks highest**, and run a follow-up
    test on that targeted group with complaints as a co-primary guardrail.
    """)


if __name__ == "__main__":
    app.run()
