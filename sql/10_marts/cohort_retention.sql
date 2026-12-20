-- Acquisition cohort x months since join: share of the cohort still active.
CREATE OR REPLACE TABLE cohort_retention AS
WITH cohorts AS (
    SELECT join_month AS cohort, count(*) AS cohort_size
    FROM stg_customers
    WHERE join_month >= 0
    GROUP BY 1
),
activity AS (
    SELECT c.join_month AS cohort, a.month - c.join_month AS months_since_join, count(*) AS active
    FROM stg_activity a
    JOIN stg_customers c USING (customer_id)
    WHERE c.join_month >= 0
    GROUP BY 1, 2
)
SELECT a.cohort, a.months_since_join, c.cohort_size, a.active,
       a.active / c.cohort_size AS retention
FROM activity a
JOIN cohorts c USING (cohort)
ORDER BY 1, 2;
