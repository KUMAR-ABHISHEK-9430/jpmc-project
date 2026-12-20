# Test plan: retention offer

Written before the readout. Changes after launch must be logged at the bottom with a reason.

## Hypothesis

A retention offer (a fee waiver worth up to £40 to the bank per acceptor) reduces 3-month churn among at-risk customers.

- H0: churn(treatment) = churn(control)
- H1: churn(treatment) ≠ churn(control), two-sided, α = 0.05

## Population and allocation

- **Eligible:** active at the end of month 17 (June 2026), tenure ≥ 6 months, no salary credit in months 15 to 17. These customers churn at roughly 7 to 10% over 3 months.
- **Enrolment:** a random 80% of eligible customers; the other 20% are untouched and excluded from the analysis.
- **Unit:** customer. **Split:** 50/50 by a random draw at enrolment.
- **Exposure:** offer sent at the start of month 18 (July 2026).

## Metrics

| Type | Metric | Window |
|---|---|---|
| Primary | 3-month churn (account closed) | months 18 to 20 |
| Secondary | products held, balance (customers still active in month 20) | month 20 |
| Guardrail | complaints per customer | months 18 to 20 |
| Guardrail | offer cost (£40 × acceptors) | months 18 to 20 |

Only the primary metric decides the launch. Secondary metrics are reported with unadjusted CIs and labelled as such. Two guardrails, each at α = 0.05; a significant rise in complaints triggers a review rather than an automatic stop.

## Power

Baseline 3-month churn for this profile over the past year: 7 to 10%, so the plan uses **p = 8%**.

n per arm ≈ 2·(z₀.₉₇₅ + z₀.₈)²·p(1−p) / δ²

| MDE (pp) | n per arm (80% power) |
|---|---|
| 0.8 | 18,053 |
| 1.0 | 11,554 |
| 1.2 | 8,024 |

Expected enrolment is about 15,500 per arm, so the MDE at 80% power is about **0.85 pp**. A 1 pp effect has about 91% power (analytic) and 93% in a 4,000-run simulation. The MDE curve is in `reports/experiment/mde_curve.png`.

## Analysis

1. **SRM check:** chi-square on arm counts; p < 0.001 stops the readout.
2. **Primary:** difference in churn rates, 95% normal-approximation CI, checked with a bootstrap CI.
3. **Variance reduction:** CUPED with a pre-period covariate (3-month average logins at month 17). Also CUPAC, using the churn model's month-17 score as the covariate. The CUPED estimate is reported next to the raw one, not instead of it.
4. **Segments:** income band, tenure band and pre-period risk decile. Exploratory only: these generate hypotheses for the next test, not decisions.

## Stopping rule

Fixed horizon: one readout after month 20 closes. No interim looks at the primary metric. `experiment/sequential.py` shows how daily peeking inflates the false-positive rate in an A/A test.

## Decision rule

- Ship to the eligible population if the CI is entirely below 0 and the complaint guardrail is not significantly worse.
- If the result is not significant, report the CI and the power achieved, and do not ship a segment-only version off the back of this test.
