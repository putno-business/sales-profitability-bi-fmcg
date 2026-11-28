-- Q9. Kesehatan stok 2025 per produk: turnover, days of inventory, bulan berisiko stockout, stok mati
WITH m AS (
  SELECT product_id, year_month, SUM(shipped_qty) AS shipped, SUM(closing_qty) AS closing,
         SUM(opening_qty) AS opening,
         SUM(CASE WHEN shipped_qty > 0 AND closing_qty < 0.25 * shipped_qty THEN 1 ELSE 0 END) AS low_cover_cells
  FROM fct_inventory_monthly WHERE year_month >= '2025' GROUP BY 1, 2
)
SELECT m.product_id, p.product_name, p.category,
       SUM(m.shipped) AS units_shipped_2025,
       ROUND(AVG((m.opening + m.closing) / 2.0)) AS avg_stock_units,
       ROUND(SUM(m.shipped) / NULLIF(AVG((m.opening + m.closing) / 2.0), 0), 2) AS inventory_turnover,
       ROUND(365.0 * AVG((m.opening + m.closing) / 2.0) / NULLIF(SUM(m.shipped), 0)) AS days_of_inventory,
       SUM(m.low_cover_cells) AS low_cover_area_months,
       ROUND(MAX(CASE WHEN m.year_month = '2025-12' THEN m.closing END) * p.current_unit_cost) AS stock_value_dec2025
FROM m JOIN dim_product p USING (product_id)
GROUP BY 1, 2, 3 ORDER BY days_of_inventory DESC;
