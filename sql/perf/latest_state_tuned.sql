-- Same result: pick the latest row with QUALIFY first, then join the small result.
WITH latest AS (
    SELECT customer_id, value_12m_proxy
    FROM customer_value
    QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY month DESC) = 1
)
SELECT c.region, avg(l.value_12m_proxy) AS avg_value, count(*) AS n
FROM latest l
JOIN stg_customers c USING (customer_id)
GROUP BY 1
ORDER BY 1;
