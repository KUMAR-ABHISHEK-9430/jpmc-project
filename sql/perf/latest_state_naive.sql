-- Latest value per customer, joining the full tables before filtering.
SELECT c.region, avg(v.value_12m_proxy) AS avg_value, count(*) AS n
FROM customer_month m
JOIN customer_value v USING (customer_id, month)
JOIN stg_customers c USING (customer_id)
WHERE m.month = (SELECT max(m2.month) FROM customer_month m2 WHERE m2.customer_id = m.customer_id)
GROUP BY 1
ORDER BY 1;
