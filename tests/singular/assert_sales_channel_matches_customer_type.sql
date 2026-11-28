-- Channel penjualan di transaksi harus konsisten dengan tipe pelanggan
SELECT s.order_line_key, s.sales_channel, c.customer_type
FROM fct_sales s JOIN dim_customer c USING (customer_id)
WHERE s.sales_channel <> c.customer_type;
