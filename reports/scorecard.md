# Scorecard: estimates vs planted truth

Percentage-point rows are shown in pp.

| area                             | method              |   estimate |   truth |   error | ci_covers_truth   |
|:---------------------------------|:--------------------|-----------:|--------:|--------:|:------------------|
| offer ATE (churn, pp)            | A/B diff in means   |     -0.731 |  -1.085 |   0.355 | True              |
| offer ATE (churn, pp)            | A/B + CUPED         |     -0.723 |  -1.085 |   0.362 | True              |
| offer ATE (churn, pp)            | A/B + CUPAC         |     -0.729 |  -1.085 |   0.356 | True              |
| offer complaints per customer    | A/B diff in means   |      0.03  |   0.031 |  -0.001 | True              |
| fee change, variant A (pp/month) | 2x2 DiD             |      0.378 |   0.432 |  -0.055 | True              |
| fee change, variant A (pp/month) | DiD + group trend   |      0.379 |   0.432 |  -0.054 | True              |
| fee change, variant B (pp/month) | 2x2 DiD             |      1.083 |   0.608 |   0.475 | False             |
| fee change, variant B (pp/month) | DiD + group trend   |      0.529 |   0.608 |  -0.079 | True              |
| RM campaign ATT (pp)             | naive called vs not |      3.113 |  -4.023 |   7.136 |                   |
| RM campaign ATT (pp)             | PS matching         |     -1.847 |  -4.023 |   2.176 |                   |
| RM campaign ATT (pp)             | IPW                 |     -2.032 |  -4.023 |   1.991 | False             |

## Targeting policies, true effects

| policy              |   targeted |   saves |   cost |   net_profit |
|:--------------------|-----------:|--------:|-------:|-------------:|
| target everyone     |      31784 |     345 | 225244 |      -131139 |
| churn risk, top 15% |       4768 |      86 |  33789 |       -17436 |
| churn risk, top 5%  |       1589 |      45 |  11261 |        -2432 |
| uplift, top 15%     |       4768 |     174 |  33789 |        11454 |

## Who gets targeted (share of hidden segment)

| segment      |   uplift |   churn risk |   everyone |
|:-------------|---------:|-------------:|-----------:|
| lost_cause   |    0.082 |        0.188 |      0.051 |
| other        |    0.221 |        0.207 |      0.379 |
| persuadable  |    0.539 |        0.369 |      0.258 |
| sleeping_dog |    0.055 |        0.228 |      0.136 |
| sure_thing   |    0.103 |        0.008 |      0.175 |
