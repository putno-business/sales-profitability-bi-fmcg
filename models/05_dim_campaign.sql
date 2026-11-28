CREATE TABLE dim_campaign AS
SELECT campaign_id, campaign_name, marketing_channel, target_category, start_date, end_date,
       CAST(julianday(end_date) - julianday(start_date) + 1 AS INTEGER) AS duration_days
FROM stg_campaigns;
