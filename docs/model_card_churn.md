# Model card: 3-month churn

## Purpose

Rank active retail customers by their chance of closing their account in the next 3 months, so the retention team can size and prioritise outreach. It is **not** a targeting model for offers on its own: churn risk and response to an offer are different things (see `notebooks/04_uplift_targeting.py`).

## Data

- Source: `customer_month` mart (one row per active customer-month), simulated bank, Jan 2025 to Dec 2026.
- Snapshot: end of month *s*; customer must be active at the end of *s*.
- Label: account closed in months *s+1* to *s+3*.
- Split by time: train on snapshots 3 to 12 (1.31M rows), validate on 13 to 14, test on 15 to 16 (254k rows).

## Features

Logins (month and 3-month average), transactions, card spend and balance (3-month averages, log), complaints and outbound transfers (3-month sums), months with a salary credit, products held and their 3-month change, month-on-month login change, tenure, fee level, plus age band, income band, acquisition channel and region.

Every feature is computed from rows dated at or before the snapshot. `tests/test_no_leakage.py` checks this, and a single-feature AUC scan drops anything above 0.9 (it catches the deliberately leaky `months_to_last_row`).

## Models

| | ROC-AUC | PR-AUC | Brier | ECE |
|---|---|---|---|---|
| Logistic (L2, standardised) | 0.697 | 0.117 | 0.0488 | 0.0088 |
| LightGBM (early stopped) | 0.696 | 0.120 | 0.0488 | 0.0083 |
| Logistic + Platt | 0.697 | 0.117 | 0.0487 | 0.0033 |
| LightGBM + isotonic | 0.696 | 0.117 | 0.0486 | 0.0028 |

Test base rate 5.3%. Top decile lift 2.6x, and the top two deciles capture 43% of churners.

**Chosen model: logistic regression with Platt scaling.** LightGBM adds nothing measurable here, and the logistic model is easier to explain, monitor and challenge.

## Main drivers (odds ratio per 1 SD)

Lower churn: more transactions (0.69), salary credits (0.73), more products (0.78), more logins (0.84). Higher churn: outbound transfers to other banks (1.17). Drop-column importance agrees: salary months, products and transactions matter most.

## Calibration and stability

- Raw scores over-predict in the top bins; Platt scaling fitted on the validation months brings ECE from 0.009 to 0.003.
- Score PSI train → test: 0.009. Worst feature PSI: 0.026 (products held). Both are well under the 0.1 watch line.
- Coefficients refitted on four rolling windows keep their sign for every main driver (`reports/churn/coef_stability.csv`).

## Monitoring

Recompute PSI on the score and the top features monthly. Investigate at 0.1, retrain at 0.25 or if top-decile lift falls below 2x.

## Limitations

- The data is simulated, so real-world AUC will differ. The point is the method, not the number.
- Test months overlap the RM campaign (month 15), which lowers churn for called customers and slightly depresses test-month labels.
- Price sensitivity is only partly observable (through outbound transfers), which caps the achievable AUC.
