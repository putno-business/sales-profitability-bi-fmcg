CREATE TABLE fct_marketing_spend AS
SELECT spend_date AS date_key, campaign_id, marketing_channel, spend_idr, impressions, clicks
FROM stg_marketing_spend;
