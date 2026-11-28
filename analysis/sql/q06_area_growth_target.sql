-- Q6. Area mana yang tumbuh & mana yang gagal capai target 2025?
WITH a AS (
  SELECT sales_area,
         SUM(CASE WHEN year_month < '2025' THEN actual_net_revenue END) AS rev_2024,
         SUM(CASE WHEN year_month >= '2025' THEN actual_net_revenue END) AS rev_2025,
         SUM(CASE WHEN year_month >= '2025' THEN sales_target_idr END) AS target_2025,
         SUM(CASE WHEN year_month >= '2025' THEN actual_gross_profit END) AS gp_2025
  FROM mart_target_vs_actual GROUP BY 1
)
SELECT sales_area, ROUND(rev_2024) AS rev_2024, ROUND(rev_2025) AS rev_2025,
       ROUND(rev_2025 / rev_2024 - 1, 4) AS yoy_growth,
       ROUND(target_2025) AS target_2025, ROUND(rev_2025 / target_2025, 4) AS achievement_2025,
       ROUND(gp_2025 / rev_2025, 4) AS gm_2025
FROM a ORDER BY yoy_growth DESC;
