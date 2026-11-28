CREATE TABLE fct_sales_target AS
SELECT target_month AS year_month, sales_area, category, sales_target_idr
FROM stg_sales_targets;
