-- Q3. Kategori mana yang tumbuh revenue-nya tapi tergerus margin-nya?
WITH y AS (
  SELECT p.category, substr(s.date_key, 1, 4) AS yr,
         SUM(s.net_revenue) AS rev, SUM(s.gross_profit) AS gp, SUM(s.quantity) AS units,
         SUM(s.cogs) * 1.0 / SUM(s.quantity) AS avg_unit_cost, SUM(s.gross_revenue) * 1.0 / SUM(s.quantity) AS avg_unit_price
  FROM fct_sales s JOIN dim_product p USING (product_id) GROUP BY 1, 2
)
SELECT a.category,
       ROUND(a.rev) AS rev_2024, ROUND(b.rev) AS rev_2025, ROUND(b.rev / a.rev - 1, 4) AS rev_growth,
       ROUND(a.gp) AS gp_2024, ROUND(b.gp) AS gp_2025, ROUND(b.gp / a.gp - 1, 4) AS gp_growth,
       ROUND(a.gp / a.rev, 4) AS gm_2024, ROUND(b.gp / b.rev, 4) AS gm_2025,
       ROUND(b.avg_unit_price / a.avg_unit_price - 1, 4) AS price_change,
       ROUND(b.avg_unit_cost / a.avg_unit_cost - 1, 4) AS cost_change
FROM y a JOIN y b ON a.category = b.category AND a.yr = '2024' AND b.yr = '2025'
ORDER BY rev_2025 DESC;
