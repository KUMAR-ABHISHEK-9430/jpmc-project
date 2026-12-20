-- Spine: one row per active customer-month, with point-in-time rolling features.
CREATE OR REPLACE TABLE customer_month AS
WITH base AS (
    SELECT
        a.*,
        c.region,
        c.age_band,
        c.income_band,
        c.acq_channel,
        c.join_month,
        a.month - c.join_month AS tenure_months,
        1 + a.has_card::INT + a.has_savings::INT + a.has_loan::INT AS n_products,
        cl.close_month
    FROM stg_activity a
    JOIN stg_customers c USING (customer_id)
    LEFT JOIN stg_closures cl USING (customer_id)
)
SELECT
    *,
    avg(logins) OVER w3 AS logins_3m_avg,
    avg(txn_count) OVER w3 AS txn_3m_avg,
    avg(card_spend) OVER w3 AS spend_3m_avg,
    avg(balance) OVER w3 AS balance_3m_avg,
    sum(complaints) OVER w3 AS complaints_3m,
    sum(ext_transfers) OVER w3 AS ext_transfers_3m,
    sum(salary_credited::INT) OVER w3 AS salary_months_3m,
    logins - lag(logins) OVER w AS logins_mom_change,
    n_products - lag(n_products, 3) OVER w AS products_change_3m,
    -- looks into the future on purpose; only used to test the leakage scan
    max(month) OVER (PARTITION BY customer_id) - month AS months_to_last_row,
    coalesce(close_month = month, FALSE) AS churned_this_month,
    coalesce(close_month > month AND close_month <= month + 3, FALSE) AS churn_next_3m
FROM base
WINDOW
    w AS (PARTITION BY customer_id ORDER BY month),
    w3 AS (PARTITION BY customer_id ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW);
