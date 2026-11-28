-- Q2. Tren bulanan revenue, gross profit, margin
SELECT substr(date_key, 1, 7) AS year_month,
       ROUND(SUM(net_revenue)) AS net_revenue,
       ROUND(SUM(gross_profit)) AS gross_profit,
       ROUND(SUM(gross_profit) / SUM(net_revenue), 4) AS gross_margin,
       COUNT(DISTINCT order_id) AS orders
FROM fct_sales GROUP BY 1 ORDER BY 1;
