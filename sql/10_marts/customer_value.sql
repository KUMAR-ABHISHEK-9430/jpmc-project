-- Monthly value proxy in GBP; assumptions are in docs/metric_definitions.md.
CREATE OR REPLACE TABLE customer_value AS
WITH monthly AS (
    SELECT
        customer_id,
        month,
        coalesce(balance, balance_3m_avg, 0) * 0.025 / 12 AS deposit_margin,
        card_spend * 0.002 AS interchange,
        fee_level * 3.0 AS fee_income,
        has_loan::INT * 15.0 AS loan_margin,
        4.0 AS servicing_cost
    FROM customer_month
)
SELECT
    *,
    deposit_margin + interchange + fee_income + loan_margin - servicing_cost AS monthly_value,
    12 * avg(deposit_margin + interchange + fee_income + loan_margin - servicing_cost)
        OVER (PARTITION BY customer_id ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
        AS value_12m_proxy
FROM monthly;
