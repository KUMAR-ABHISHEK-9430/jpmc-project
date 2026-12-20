# Decision memo: retention offer

**To:** Head of Retention · **Re:** should we roll out the fee-waiver retention offer?

## Recommendation

**Do not roll the offer out to everyone. Send it only to the ~15% of at-risk customers that the uplift model ranks highest.** In the test population that targeted version would have made about **£11k** net, while a blanket roll-out would have lost about **£131k**.

## What we tested

Customers with 6+ months on book and no salary credit in the last 3 months churn at about 8% a quarter. In July 2026 we randomly split 31,800 of them: half got the offer (a fee waiver costing £20 per acceptor), half did not.

## What we found

- **The offer works on average.** 3-month churn fell from 7.7% to 6.9%, a reduction of 0.7 points (95% range 0.2 to 1.3 points). The result is statistically significant.
- **It also raised complaints** by about 40% (0.08 to 0.11 per customer over the quarter). That is significant and needs a look before any roll-out.
- **It is too expensive to give everyone.** About 35% accept, so each customer we target costs about £7. A saved customer is worth about £350 over three years, but on average only 1 in 100 targeted customers is saved, so a blanket roll-out does not pay.
- **Targeting the riskiest customers does not fix it.** Many high-risk customers leave whether or not they get the offer, and some react badly to the contact and leave sooner. Risk-based targeting at the same budget would have lost about £17k.
- **Targeting by predicted response does.** A model trained on the test data to predict who responds picks a group where the offer saves about twice as many customers per pound.

## Risks

- The response model was trained on one test in one quarter. Its gains should be confirmed before scaling.
- Complaints went up. We do not yet know why.
- Our customer value figure is a simple proxy (deposit margin, interchange, fees, loan margin, servicing cost). If the true value is lower, the profitable target group shrinks.

## Next step

Run a second test only on the top 15% by predicted response, with a random holdout inside that group, complaints as a co-primary guardrail, and a fixed 3-month horizon. Expected cost: about £34k in offers for 4,800 customers.
