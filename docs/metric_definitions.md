# Metric definitions

All months are calendar months, indexed from 0 = January 2025. Tables live in `data/warehouse.duckdb`.

## Customer status

| Metric | Definition |
|---|---|
| **Active** in month *m* | Customer has a row in `stg_activity` for month *m*: joined on or before *m* and not closed before *m*. |
| **Churned** in month *m* | `stg_closures.close_month = m`. The closure month is the last active month. |
| **Churn (3-month label)** at snapshot *s* | Active at the end of month *s* and closed in months *s+1* to *s+3*. Features may only use data from months ≤ *s*. |
| **Retained** at *k* months | Still active *k* months after the join month (`cohort_retention`). |
| **Tenure** | Months since join month. |
| **Products held** | Current account (always) + card + savings + loan, so 1 to 4. |

## Funnel (`engagement_funnel`)

New customers who joined in months 0 to 11, so every one has 12 months of follow-up. Steps are cumulative:

1. Onboarded: joined.
2. First transaction: any transaction in the first 3 months.
3. Salary credited: any month with a salary credit in the first 6 months.
4. Two or more products: at any point in the first 6 months.
5. Active at 12 months: still has a row 12 months after joining.

## Value proxy (`customer_value`)

A simple monthly contribution in GBP. It is a proxy, not a P&L.

| Component | Assumption |
|---|---|
| Deposit margin | 2.5% a year on the month's balance (last 3-month average if missing) |
| Interchange | 0.2% of card spend (UK debit interchange cap) |
| Fee income | £3 × fee level (fee level 1.0 is the standard account fee) |
| Loan margin | £15 a month if the customer holds a loan |
| Servicing cost | £4 a month per customer |

`value_12m_proxy` = 12 × the average monthly value over the last 3 months. It is used to price a saved customer.

## Experiment metrics (retention offer)

| Metric | Definition |
|---|---|
| Primary | 3-month churn: closed in months 18 to 20, among enrolled customers |
| Secondary | Products held and balance in month 20 (if still active) |
| Guardrail: complaints | Complaints per enrolled customer during months 18 to 20 |
| Guardrail: cost | Offer cost = £20 × acceptors |

## Data validation

`sql/90_validation/checks.sql` must return zero failures for: unique `(customer_id, month)` in the spine, unique customers after dedupe, no orphan activity or closures, no activity after closure or before join, balance null rate under 1%, months in range, valid offer arms, offer customers active when assigned, and spine row count equal to staging.

## Profit of a targeting policy

- **Value of a saved customer:** `clv_proxy` = 3 × `value_12m_proxy` at month 17 (three-year horizon, undiscounted, floored at 0).
- **Cost:** £20 × expected acceptors (acceptance rate measured in the test, about 35%), so about £7 per targeted customer.
- **Net profit** of targeting a set S = Σ over S of (churn reduction × `clv_proxy`) − cost. Customers whose churn the offer raises ("sleeping dogs") count as negative saves, so pushing them out is a cost.
- On held-out test data, the churn reduction for a set is estimated with inverse-probability weights from the randomised split; the scorecard recomputes it with the true individual effects.
