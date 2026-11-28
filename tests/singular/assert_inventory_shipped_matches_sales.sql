-- severity: warn
-- Rekonsiliasi: qty keluar gudang (inventory) vs qty terjual tercatat (fct_sales) per produk x area x bulan.
-- Selisih = transaksi yang dikarantina ETL (barang sudah keluar, tapi record penjualannya tidak valid).
-- Ditandai WARN agar ditindaklanjuti tim finance/sales admin, bukan disembunyikan.
WITH s AS (
    SELECT product_id, sales_area, substr(date_key, 1, 7) AS year_month, SUM(quantity) AS sold_qty
    FROM fct_sales GROUP BY 1, 2, 3
)
SELECT i.product_id, i.warehouse_area, i.year_month, i.shipped_qty, COALESCE(s.sold_qty, 0) AS sold_qty
FROM fct_inventory_monthly i
LEFT JOIN s ON s.product_id = i.product_id AND s.sales_area = i.warehouse_area AND s.year_month = i.year_month
WHERE i.shipped_qty <> COALESCE(s.sold_qty, 0);
