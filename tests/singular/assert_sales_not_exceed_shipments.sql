-- Aturan keras: qty terjual tidak boleh melebihi qty yang keluar dari gudang
WITH s AS (
    SELECT product_id, sales_area, substr(date_key, 1, 7) AS year_month, SUM(quantity) AS sold_qty
    FROM fct_sales GROUP BY 1, 2, 3
)
SELECT s.*, i.shipped_qty
FROM s LEFT JOIN fct_inventory_monthly i
  ON i.product_id = s.product_id AND i.warehouse_area = s.sales_area AND i.year_month = s.year_month
WHERE s.sold_qty > COALESCE(i.shipped_qty, 0);
