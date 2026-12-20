-- Raw parquet exposed as views. {raw} is filled in by the loader.
CREATE OR REPLACE VIEW raw_customers AS SELECT * FROM read_parquet('{raw}/customers.parquet');
CREATE OR REPLACE VIEW raw_activity AS SELECT * FROM read_parquet('{raw}/monthly_activity.parquet');
CREATE OR REPLACE VIEW raw_closures AS SELECT * FROM read_parquet('{raw}/account_closures.parquet');
CREATE OR REPLACE VIEW raw_fee_schedule AS SELECT * FROM read_parquet('{raw}/fee_schedule.parquet');
CREATE OR REPLACE VIEW raw_campaign_calls AS SELECT * FROM read_parquet('{raw}/campaign_calls.parquet');
CREATE OR REPLACE VIEW raw_offer_assignment AS SELECT * FROM read_parquet('{raw}/offer_assignment.parquet');
CREATE OR REPLACE VIEW raw_activity_b AS SELECT * FROM read_parquet('{raw}/variant_b/activity_b.parquet');
CREATE OR REPLACE VIEW raw_closures_b AS SELECT * FROM read_parquet('{raw}/variant_b/closures_b.parquet');
