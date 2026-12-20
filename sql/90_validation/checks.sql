-- Each check returns one row: name and number of failing rows. All must be 0.
SELECT 'customer_month_unique' AS check_name, count(*) AS failures
FROM (SELECT customer_id, month FROM customer_month GROUP BY 1, 2 HAVING count(*) > 1)
UNION ALL
SELECT 'customers_unique', count(*)
FROM (SELECT customer_id FROM stg_customers GROUP BY 1 HAVING count(*) > 1)
UNION ALL
SELECT 'no_unknown_region', count(*) FROM stg_customers WHERE region = 'UNKNOWN'
UNION ALL
SELECT 'no_orphan_activity', count(*)
FROM stg_activity a ANTI JOIN stg_customers c USING (customer_id)
UNION ALL
SELECT 'no_orphan_closures', count(*)
FROM stg_closures a ANTI JOIN stg_customers c USING (customer_id)
UNION ALL
SELECT 'no_activity_after_closure', count(*)
FROM stg_activity a JOIN stg_closures c USING (customer_id) WHERE a.month > c.close_month
UNION ALL
SELECT 'no_activity_before_join', count(*)
FROM stg_activity a JOIN stg_customers c USING (customer_id) WHERE a.month < c.join_month
UNION ALL
SELECT 'balance_null_rate_below_1pct', (avg((balance IS NULL)::INT) >= 0.01)::INT FROM stg_activity
UNION ALL
SELECT 'months_in_range', count(*) FROM stg_activity WHERE month NOT BETWEEN 0 AND {last_month}
UNION ALL
SELECT 'offer_arms_valid', count(*) FROM stg_offer_assignment WHERE arm NOT IN ('treatment', 'control')
UNION ALL
SELECT 'offer_customers_active_at_assignment', count(*)
FROM stg_offer_assignment o
ANTI JOIN stg_activity a ON a.customer_id = o.customer_id AND a.month = o.assigned_month
UNION ALL
SELECT 'spine_matches_staging', abs((SELECT count(*) FROM customer_month) - (SELECT count(*) FROM stg_activity));
