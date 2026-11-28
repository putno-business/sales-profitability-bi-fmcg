-- Q4. Produk omzet besar tapi margin tipis (kandidat review harga/diskon)
SELECT s.product_id, p.product_name, p.category,
       ROUND(SUM(s.net_revenue)) AS net_revenue,
       ROUND(SUM(s.gross_profit)) AS gross_profit,
       ROUND(SUM(s.gross_profit) / SUM(s.net_revenue), 4) AS gross_margin,
       ROUND(SUM(s.discount_amount) / SUM(s.gross_revenue), 4) AS discount_rate,
       RANK() OVER (ORDER BY SUM(s.net_revenue) DESC) AS revenue_rank,
       RANK() OVER (ORDER BY SUM(s.gross_profit) DESC) AS profit_rank
FROM fct_sales s JOIN dim_product p USING (product_id)
GROUP BY 1, 2, 3 ORDER BY net_revenue DESC;
