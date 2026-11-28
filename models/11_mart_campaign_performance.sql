-- mart: performa kampanye. Atribusi = order line yang memakai kode kampanye (promo code / voucher).
CREATE TABLE mart_campaign_performance AS
SELECT
    c.campaign_id, c.campaign_name, c.marketing_channel, c.target_category,
    c.start_date, c.end_date, c.duration_days,
    m.spend_idr, m.impressions, m.clicks,
    COALESCE(s.attributed_orders, 0)        AS attributed_orders,
    COALESCE(s.attributed_net_revenue, 0)   AS attributed_net_revenue,
    COALESCE(s.attributed_gross_profit, 0)  AS attributed_gross_profit,
    COALESCE(s.attributed_discount, 0)      AS attributed_discount,
    ROUND(COALESCE(s.attributed_net_revenue, 0) / m.spend_idr, 2)  AS roas,
    ROUND((COALESCE(s.attributed_gross_profit, 0) - m.spend_idr) / m.spend_idr, 2) AS profit_roi
FROM dim_campaign c
JOIN (SELECT campaign_id, SUM(spend_idr) AS spend_idr, SUM(impressions) AS impressions, SUM(clicks) AS clicks
      FROM fct_marketing_spend GROUP BY campaign_id) m USING (campaign_id)
LEFT JOIN (SELECT campaign_id, COUNT(DISTINCT order_id) AS attributed_orders,
                  SUM(net_revenue) AS attributed_net_revenue, SUM(gross_profit) AS attributed_gross_profit,
                  SUM(discount_amount) AS attributed_discount
           FROM fct_sales WHERE campaign_id IS NOT NULL GROUP BY campaign_id) s USING (campaign_id);
