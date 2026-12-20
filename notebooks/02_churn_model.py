import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS

    r = json.loads((RESULTS / "churn.json").read_text())
    D = REPORTS / "churn"
    return D, mo, pd, r


@app.cell
def _(mo, r):
    m = r["metrics_test"]
    mo.md(
        f"""
        # 02: Churn model

        **Label:** account closed in the 3 months after a snapshot. **Features:** only data up to the
        snapshot month. **Split by time:** train on snapshots 3 to 12, validate on 13 to 14, test on 15 to 16.

        | model | ROC-AUC | PR-AUC | Brier | ECE |
        |---|---|---|---|---|
        | logistic | {m["logistic"]["roc_auc"]:.3f} | {m["logistic"]["pr_auc"]:.3f} | {m["logistic"]["brier"]:.4f} | {m["logistic"]["ece"]:.4f} |
        | LightGBM | {m["lightgbm"]["roc_auc"]:.3f} | {m["lightgbm"]["pr_auc"]:.3f} | {m["lightgbm"]["brier"]:.4f} | {m["lightgbm"]["ece"]:.4f} |
        | logistic + Platt | {m["logistic + platt"]["roc_auc"]:.3f} | {m["logistic + platt"]["pr_auc"]:.3f} | {m["logistic + platt"]["brier"]:.4f} | {m["logistic + platt"]["ece"]:.4f} |
        | LightGBM + isotonic | {m["lightgbm + isotonic"]["roc_auc"]:.3f} | {m["lightgbm + isotonic"]["pr_auc"]:.3f} | {m["lightgbm + isotonic"]["brier"]:.4f} | {m["lightgbm + isotonic"]["ece"]:.4f} |

        Base rate on the test months: {m["logistic"]["base_rate"]:.1%}.

        **LightGBM does not earn its complexity here.** Its AUC is within 0.001 of the logistic model. For a
        bank model that needs to be explained to risk and audit, I would ship the logistic model with Platt
        scaling.
        """
    )


@app.cell
def _(D, mo, r):
    mo.vstack(
        [
            mo.md(
                f"""
                ## Lift

                The top decile churns at **{r["top_decile_lift"]["logistic"]:.1f}x** the base rate, and the top two
                deciles hold **{r["top2_decile_capture"]["logistic"]:.0%}** of churners.
                """
            ),
            mo.image(D / "decile_lift.png", width=560),
        ]
    )


@app.cell
def _(D, pd):
    pd.read_csv(D / "decile_lift_logistic.csv")


@app.cell
def _(D, mo):
    mo.vstack(
        [
            mo.md("## Calibration\n\nBoth raw models over-predict at the top. Calibrating on the validation months fixes it."),
            mo.image(D / "reliability.png", width=480),
        ]
    )


@app.cell
def _(D, mo, pd, r):
    mo.vstack(
        [
            mo.md(
                f"""
                ## Leakage checks

                A feature that predicts churn on its own with AUC above 0.9 is almost always a leak. I planted one
                (`months_to_last_row`, which looks at future rows) and the scan dropped it:
                **{", ".join(r["dropped_by_leakage_scan"])}**. `tests/test_no_leakage.py` also checks that every
                feature is dated before the label window and that rolling windows never look forward.
                """
            ),
            pd.read_csv(D / "leakage_scan.csv").head(6),
        ]
    )


@app.cell
def _(D, mo, pd):
    mo.vstack(
        [
            mo.md("## What drives the score (odds ratio per 1 SD)"),
            pd.read_csv(D / "odds_ratios.csv").head(10),
            mo.md("Drop-column importance (validation AUC lost when a feature is removed):"),
            pd.read_csv(D / "drop_column_importance.csv").head(8),
            mo.image(D / "shap_summary.png", width=560),
        ]
    )


@app.cell
def _(D, mo, pd, r):
    mo.vstack(
        [
            mo.md(
                f"""
                ## Stability

                Score PSI between train and test months is **{r["score_psi"]:.3f}** and the worst feature PSI is
                **{r["max_feature_psi"]:.3f}**, both under the 0.1 watch threshold. Coefficients fitted on rolling
                windows keep their sign:
                """
            ),
            pd.read_csv(D / "coef_stability.csv").head(10),
        ]
    )


if __name__ == "__main__":
    app.run()
