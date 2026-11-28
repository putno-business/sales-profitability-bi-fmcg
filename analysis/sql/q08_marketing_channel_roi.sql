-- Q8. Channel marketing mana yang menghasilkan profit, bukan hanya omzet?
SELECT marketing_channel,
       COUNT(*) AS campaigns,
       ROUND(SUM(spend_idr)) AS spend,
       SUM(attributed_orders) AS attributed_orders,
       ROUND(SUM(attributed_net_revenue)) AS attributed_revenue,
       ROUND(SUM(attributed_gross_profit)) AS attributed_gross_profit,
       ROUND(SUM(attributed_discount)) AS discount_given,
       ROUND(SUM(attributed_net_revenue) / SUM(spend_idr), 2) AS roas,
       ROUND((SUM(attributed_gross_profit) - SUM(spend_idr)) / SUM(spend_idr), 2) AS profit_roi,
       ROUND(SUM(clicks) * 1.0 / NULLIF(SUM(impressions), 0), 4) AS ctr
FROM mart_campaign_performance GROUP BY 1 ORDER BY profit_roi DESC;
