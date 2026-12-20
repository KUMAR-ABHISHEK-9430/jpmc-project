import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json

    import marimo as mo
    import pandas as pd

    from retention_lab.steps.common import REPORTS, RESULTS
    from retention_lab.warehouse import connect

    con = connect(read_only=True)
    eda = json.loads((RESULTS / "eda.json").read_text())
    return REPORTS, con, eda, mo, pd


@app.cell
def _(mo):
    mo.md("""
    # 01: Cohorts, funnel and who churns

    Everything here comes from the DuckDB marts in `sql/10_marts`. The question for this notebook:
    **where do customers drop off, and which observable traits go with churn?**
    """)


@app.cell
def _(REPORTS, eda, mo):
    mo.vstack(
        [
            mo.md(
                f"""
                ## Cohort retention

                On average a new cohort keeps **{eda["retention_3m_avg"]:.0%}** of customers after 3 months and
                **{eda["retention_12m_avg"]:.0%}** after 12. Most of the loss happens in the first six months.
                """
            ),
            mo.image(REPORTS / "eda" / "cohort_retention.png", width=640),
        ]
    )


@app.cell
def _(REPORTS, eda, mo):
    f = eda["funnel"]
    mo.vstack(
        [
            mo.md(
                f"""
                ## Funnel

                Nearly everyone transacts ({f["first_txn"] / f["onboarded"]:.0%}), but only
                {f["salary_credited"] / f["onboarded"]:.0%} move their salary in within six months. That is the
                biggest drop and the step most worth pushing on.
                """
            ),
            mo.image(REPORTS / "eda" / "funnel.png", width=560),
        ]
    )


@app.cell
def _(mo):
    cut = mo.ui.dropdown(
        ["products", "salary_last_3m", "tenure", "income", "channel", "complaint_last_3m"],
        value="products",
        label="Churn (next 3 months) by",
    )
    cut
    return (cut,)


@app.cell
def _(REPORTS, cut, pd):
    pd.read_csv(REPORTS / "eda" / f"churn_by_{cut.value}.csv")


@app.cell
def _(eda, mo):
    c = eda["churn_3m_by"]
    mo.md(
        f"""
        ## What I take from this

        1. **Products matter most.** 3-month churn falls from {c["products"]["1"]:.1%} with one product to
           {c["products"]["4"]:.1%} with four.
        2. **Salary credit halves churn** ({c["salary_last_3m"]["False"]:.1%} without vs
           {c["salary_last_3m"]["True"]:.1%} with). Customers without a salary credit are the natural
           target pool for a retention offer, which is how the test in notebook 03 is scoped.
        3. **New customers are fragile:** {c["tenure"]["0-5m"]:.1%} churn in the first 6 months vs
           {c["tenure"]["6-23m"]:.1%} after.
        4. **A recent complaint** lifts churn from {c["complaint_last_3m"]["False"]:.1%} to
           {c["complaint_last_3m"]["True"]:.1%}.
        5. **Acquisition channel barely matters** once the customer is on book, so channel mix is not a
           retention lever.
        """
    )


@app.cell
def _(con, mo):
    _df = mo.sql(
        """
        SELECT region, round(avg(churned_this_month::INT) * 100, 2) AS monthly_churn_pct
        FROM customer_month GROUP BY 1 ORDER BY 1
        """,
        engine=con,
    )


if __name__ == "__main__":
    app.run()
