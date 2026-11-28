-- dim_customer: master pelanggan + atribut turunan (order pertama/terakhir, cohort)
CREATE TABLE dim_customer AS
SELECT
    c.customer_id,
    c.customer_name,
    c.customer_type,
    c.region_id,
    r.sales_area,
    c.join_date,
    o.first_order_date,
    o.last_order_date,
    strftime('%Y-%m', o.first_order_date)         AS first_order_cohort,
    CASE WHEN o.customer_id IS NULL THEN 0 ELSE 1 END AS has_orders
FROM stg_customers c
LEFT JOIN stg_regions r ON r.region_id = c.region_id
LEFT JOIN (
    SELECT customer_id, MIN(order_date) AS first_order_date, MAX(order_date) AS last_order_date
    FROM stg_orders GROUP BY customer_id
) o ON o.customer_id = c.customer_id;
