CREATE TABLE dim_region AS
SELECT region_id, city, province, sales_area
FROM stg_regions;
