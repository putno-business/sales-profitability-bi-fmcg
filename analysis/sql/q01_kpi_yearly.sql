-- Q1. Bagaimana kinerja tahunan? (Revenue naik, apakah profit ikut naik?)
SELECT substr(date_key, 1, 4) AS year,
       COUNT(DISTINCT order_id)                           AS orders,
       COUNT(DISTINCT customer_id)                        AS active_customers,
       SUM(quantity)                                      AS units,
       ROUND(SUM(net_revenue))                            AS net_revenue,
       ROUND(SUM(gross_profit))                           AS gross_profit,
       ROUND(SUM(gross_profit) / SUM(net_revenue), 4)     AS gross_margin,
       ROUND(SUM(discount_amount) / SUM(gross_revenue), 4) AS discount_rate,
       ROUND(SUM(net_revenue) / COUNT(DISTINCT order_id)) AS avg_order_value
FROM fct_sales GROUP BY 1 ORDER BY 1;
