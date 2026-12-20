# Retention Lab

Churn modelling, A/B testing, uplift targeting and causal inference on a simulated retail bank where I know the right answer.

I built a simulator of a 200,000-customer retail bank over 24 months and planted effects in it: a randomised retention offer that helps some customers and hurts others, a regional fee change, and a relationship-manager call campaign aimed at customers who looked likely to leave. Then I ran the retention workflow an analytics team would run: SQL marts, a churn model, a power-sized A/B test, uplift targeting priced in net profit, and diff-in-diff and matching where there was no randomisation. Because the data is simulated, **every estimate is scored against the true effect.**

## Results

| Question | Method | Estimate | Truth | Verdict |
|---|---|---|---|---|
| Does the offer reduce 3-month churn? | A/B test, 31.8k customers | −0.73 pp (CI −1.30 to −0.16) | −1.09 pp | CI covers truth |
| Does it raise complaints? | A/B guardrail | +0.030 per customer | +0.031 | CI covers truth |
| Fee change, parallel trends | 2x2 diff-in-diff | +0.38 pp/month | +0.43 | CI covers truth |
| Fee change, pre-existing trend | 2x2 diff-in-diff | +1.08 pp/month | +0.61 | **Biased by 78%**, flagged by the event study (pre-trend p < 1e-7) |
| | DiD + group trend | +0.53 pp/month | +0.61 | CI covers truth |
| RM campaign effect on the called | naive comparison | +3.1 pp | −4.0 pp | Wrong sign |
| | propensity matching / IPW | −1.8 / −2.0 pp | −4.0 pp | Right sign, half the size: hidden confounding (E-value 1.8) |

**Who to target** (true effects, same budget of 4,768 offers):

| Policy | Customers saved | Net profit |
|---|---|---|
| Offer to everyone (31.8k) | 345 | −£131k |
| Top 15% by churn risk | 86 | −£17k |
| **Top 15% by predicted uplift** | **174** | **+£11k** |

Risk-based targeting spends 42% of its budget on customers who leave anyway or whom the offer drives away. Uplift targeting cuts that to 14%.

**Churn model:** logistic regression and LightGBM tie on the test months (ROC-AUC 0.697 vs 0.696, top-decile lift 2.6x). I kept the logistic model with Platt scaling (ECE 0.009 → 0.003); the score PSI between train and test is 0.009.

**A/B extras:** CUPED narrows the churn CI by under 1% but the balance CI by 62%, because a rare binary outcome has no strong pre-period predictor. In an A/A simulation, peeking daily for 60 days pushes the false-positive rate from 6% to 33%.

![Event study](reports/causal/event_study.png)

![Profit vs budget](reports/uplift/profit_vs_budget_true.png)

## How it fits together

```
configs/sim.yaml ──► simulate/ ──► data/raw/*.parquet ──► sql/ (DuckDB) ──► marts
                         │                                                   │
                         └──► data/truth/  (read only by the scorecard)      ▼
                                                    features ─► churn model ─► A/B readout ─► uplift + profit
                                                                                 diff-in-diff, matching, IPW
                                                                                              │
                                                                                 scorecard ◄──┘ vs truth
```

The simulator runs the same 24 months several times with common random numbers: once as it happened, and once per counterfactual (offer to all, offer to none, no campaign, no fee change). Each customer's outcome under each scenario gives the true effects without any modelling.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.11.

```bash
uv sync
make all          # simulate, build marts, run every step, score against truth (about 6 min)
make all N=20000  # quick run on a small population
make test         # pytest
make report       # render notebooks to reports/html
uv run marimo run notebooks/dashboard.py   # dashboard
```

## Repository map

| Path | What's there |
|---|---|
| `configs/sim.yaml` | population size, hazard coefficients, planted effect sizes, seed |
| `src/retention_lab/simulate/` | population, monthly behaviour, churn hazard, interventions, truth |
| `sql/00_staging`, `sql/10_marts` | typed and deduplicated staging, then `customer_month`, `cohort_retention`, `engagement_funnel`, `customer_value` |
| `sql/90_validation` | data checks: uniqueness, orphans, activity after closure, null rates, row reconciliation |
| `sql/perf` | a naive vs tuned query (6x faster), report in `reports/sql_performance.md` |
| `src/retention_lab/features`, `models/` | point-in-time features, churn models, calibration, PSI, T-learner uplift |
| `src/retention_lab/experiment/` | power and MDE, SRM, CIs, bootstrap, CUPED, peeking simulation |
| `src/retention_lab/causal/` | 2x2 and event-study DiD, propensity matching, IPW, balance, E-value |
| `src/retention_lab/economics/` | value proxy and policy profit |
| `src/retention_lab/steps/` | one script per pipeline stage; `scorecard_step.py` is the only reader of the truth |
| `notebooks/` | marimo notebooks 01 to 05 and a dashboard; HTML renders in `reports/html/` |
| `docs/` | metric definitions, pre-registered test plan, model card, decision memo |
| `reports/` | figures, tables and `scorecard.md` |
| `tests/` | simulator recovers planted effects, no feature leakage, SQL validation, stats checks |

## Limitations

- **The data is synthetic.** That is the point, since it lets every method be checked against the truth, but the effect sizes and the AUC say nothing about a real bank.
- **The value proxy is simple:** deposit margin, interchange, fees, loan margin and a flat servicing cost, over a 3-year undiscounted horizon. The profit ranking of the policies is robust to it; the absolute pounds are not.
- **The fee change is in 2 of 8 regions.** I cluster standard errors by customer. With so few treated regions, region-level inference would need a wild cluster bootstrap or randomisation inference.
- **The uplift model is trained and evaluated on one test** (with cross-fitting). It should be confirmed with a follow-up targeted test before scaling.
- **Matching can only fix what is observed.** The campaign result shows exactly that.
