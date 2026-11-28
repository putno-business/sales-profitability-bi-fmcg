-- mart: realisasi vs target per bulan x area x kategori
CREATE TABLE mart_target_vs_actual AS
SELECT
    t.year_month, t.sales_area, t.category, t.sales_target_idr,
    COALESCE(a.net_revenue, 0)  AS actual_net_revenue,
    COALESCE(a.gross_profit, 0) AS actual_gross_profit,
    ROUND(COALESCE(a.net_revenue, 0) / NULLIF(t.sales_target_idr, 0), 4) AS achievement_pct
FROM fct_sales_target t
LEFT JOIN (
    SELECT substr(s.date_key, 1, 7) AS year_month, s.sales_area, p.category,
           SUM(s.net_revenue) AS net_revenue, SUM(s.gross_profit) AS gross_profit
    FROM fct_sales s JOIN dim_product p USING (product_id)
    GROUP BY 1, 2, 3
) a ON a.year_month = t.year_month AND a.sales_area = t.sales_area AND a.category = t.category;
