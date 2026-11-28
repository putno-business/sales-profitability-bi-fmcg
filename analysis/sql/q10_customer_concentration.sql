-- Q10. Seberapa terkonsentrasi revenue pada pelanggan besar? (Pareto 2025)
WITH c AS (
  SELECT customer_id, SUM(net_revenue) AS rev FROM fct_sales WHERE date_key >= '2025' GROUP BY 1
), r AS (
  SELECT customer_id, rev,
         SUM(rev) OVER (ORDER BY rev DESC ROWS UNBOUNDED PRECEDING) / SUM(rev) OVER () AS cum_share,
         ROW_NUMBER() OVER (ORDER BY rev DESC) * 1.0 / COUNT(*) OVER () AS cust_pct
  FROM c
)
SELECT MIN(CASE WHEN cum_share >= 0.8 THEN cust_pct END) AS pct_customers_for_80pct_revenue,
       MAX(CASE WHEN cust_pct <= 0.10 THEN cum_share END)  AS revenue_share_top10pct_customers,
       COUNT(*) AS active_customers_2025
FROM r;
