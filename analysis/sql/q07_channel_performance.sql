-- Q7. Performa per channel penjualan
SELECT sales_channel, substr(date_key, 1, 4) AS year,
       COUNT(DISTINCT customer_id) AS customers, COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(net_revenue)) AS net_revenue, ROUND(SUM(gross_profit) / SUM(net_revenue), 4) AS gross_margin,
       ROUND(SUM(discount_amount) / SUM(gross_revenue), 4) AS discount_rate,
       ROUND(SUM(net_revenue) / COUNT(DISTINCT order_id)) AS avg_order_value
FROM fct_sales GROUP BY 1, 2 ORDER BY 1, 2;
