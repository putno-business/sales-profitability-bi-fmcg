-- Order yang membawa campaign_id harus terjadi di dalam periode kampanye
SELECT s.order_line_key, s.date_key, c.start_date, c.end_date
FROM fct_sales s JOIN dim_campaign c USING (campaign_id)
WHERE s.date_key NOT BETWEEN c.start_date AND c.end_date;
