-- New customers who joined in the first 12 months, so everyone has 12 months of follow-up.
CREATE OR REPLACE TABLE engagement_funnel AS
WITH new_customers AS (
    SELECT customer_id, join_month, acq_channel FROM stg_customers WHERE join_month BETWEEN 0 AND 11
),
flags AS (
    SELECT
        n.customer_id,
        n.acq_channel,
        bool_or(a.txn_count > 0 AND a.month - n.join_month < 3) AS first_txn,
        bool_or(a.salary_credited AND a.month - n.join_month < 6) AS salary,
        bool_or(1 + a.has_card::INT + a.has_savings::INT + a.has_loan::INT >= 2
                AND a.month - n.join_month < 6) AS multi_product,
        bool_or(a.month - n.join_month = 12) AS active_12m
    FROM new_customers n
    LEFT JOIN stg_activity a USING (customer_id)
    GROUP BY 1, 2
)
SELECT
    acq_channel,
    count(*) AS onboarded,
    count(*) FILTER (first_txn) AS first_txn,
    count(*) FILTER (first_txn AND salary) AS salary_credited,
    count(*) FILTER (first_txn AND salary AND multi_product) AS two_plus_products,
    count(*) FILTER (first_txn AND salary AND multi_product AND active_12m) AS active_12m
FROM flags
GROUP BY ROLLUP (acq_channel)
ORDER BY acq_channel NULLS FIRST;
