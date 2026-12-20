-- Typed, deduplicated staging tables. Month index 0 = {start_date}.
CREATE OR REPLACE MACRO month_idx(d) AS datediff('month', DATE '{start_date}', date_trunc('month', d));

-- keep the latest record per customer
CREATE OR REPLACE TABLE stg_customers AS
SELECT
    customer_id::INTEGER AS customer_id,
    age_band,
    income_band,
    acq_channel,
    region,
    join_date::DATE AS join_date,
    month_idx(join_date) AS join_month
FROM raw_customers
QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1;

CREATE OR REPLACE TABLE stg_activity AS
SELECT DISTINCT
    customer_id::INTEGER AS customer_id,
    month_idx(month_start) AS month,
    month_start::DATE AS month_start,
    logins::INTEGER AS logins,
    txn_count::INTEGER AS txn_count,
    card_spend::DOUBLE AS card_spend,
    balance::DOUBLE AS balance,
    salary_credited,
    complaints::INTEGER AS complaints,
    ext_transfers::INTEGER AS ext_transfers,
    has_card,
    has_savings,
    has_loan,
    fee_level::DOUBLE AS fee_level
FROM raw_activity;

CREATE OR REPLACE TABLE stg_closures AS
SELECT customer_id::INTEGER AS customer_id, closed_date::DATE AS closed_date,
       month_idx(closed_date) AS close_month, reason
FROM raw_closures;

CREATE OR REPLACE TABLE stg_fee_schedule AS
SELECT region, month_idx(month_start) AS month, monthly_fee FROM raw_fee_schedule;

CREATE OR REPLACE TABLE stg_campaign_calls AS
SELECT DISTINCT customer_id::INTEGER AS customer_id, month_idx(call_date) AS call_month FROM raw_campaign_calls;

CREATE OR REPLACE TABLE stg_offer_assignment AS
SELECT customer_id::INTEGER AS customer_id, month_idx(assigned_date) AS assigned_month, arm, accepted
FROM raw_offer_assignment;

CREATE OR REPLACE TABLE stg_activity_b AS
SELECT DISTINCT customer_id::INTEGER AS customer_id, month_idx(month_start) AS month FROM raw_activity_b;

CREATE OR REPLACE TABLE stg_closures_b AS
SELECT customer_id::INTEGER AS customer_id, month_idx(closed_date) AS close_month FROM raw_closures_b;
