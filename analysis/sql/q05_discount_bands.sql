-- Q5. Apakah diskon besar benar-benar menguntungkan?
SELECT CASE WHEN discount_pct < 0.05 THEN '1. <5%'
            WHEN discount_pct < 0.10 THEN '2. 5-10%'
            WHEN discount_pct < 0.15 THEN '3. 10-15%'
            WHEN discount_pct < 0.20 THEN '4. 15-20%'
            ELSE '5. >=20%' END AS discount_band,
       COUNT(*) AS order_lines,
       ROUND(AVG(quantity), 1) AS avg_qty_per_line,
       ROUND(SUM(net_revenue)) AS net_revenue,
       ROUND(SUM(gross_profit)) AS gross_profit,
       ROUND(SUM(gross_profit) / SUM(net_revenue), 4) AS gross_margin,
       SUM(CASE WHEN gross_profit < 0 THEN 1 ELSE 0 END) AS loss_making_lines
FROM fct_sales GROUP BY 1 ORDER BY 1;
