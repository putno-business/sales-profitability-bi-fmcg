-- fct_sales: grain = 1 baris order line. Semua ukuran uang dalam IDR.
-- COGS memakai biaya produk yang berlaku pada tanggal order (cost history).
CREATE TABLE fct_sales AS
SELECT
    o.order_id,
    o.line_no,
    o.order_id || '-' || o.line_no                          AS order_line_key,
    o.order_date                                            AS date_key,
    o.customer_id,
    o.product_id,
    cu.region_id,
    r.sales_area,
    o.sales_channel,
    o.campaign_id,
    o.quantity,
    o.unit_price,
    o.discount_pct,
    o.quantity * o.unit_price                               AS gross_revenue,
    ROUND(o.quantity * o.unit_price * o.discount_pct, 2)    AS discount_amount,
    ROUND(o.quantity * o.unit_price * (1 - o.discount_pct), 2) AS net_revenue,
    ch.unit_cost,
    o.quantity * ch.unit_cost                               AS cogs,
    ROUND(o.quantity * o.unit_price * (1 - o.discount_pct) - o.quantity * ch.unit_cost, 2) AS gross_profit
FROM stg_orders o
JOIN stg_customers cu ON cu.customer_id = o.customer_id
JOIN stg_regions r     ON r.region_id = cu.region_id
JOIN stg_product_cost_history ch
  ON ch.product_id = o.product_id
 AND o.order_date BETWEEN ch.effective_from AND ch.effective_to;
