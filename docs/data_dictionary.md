# Data dictionary (tabel utama)

## fct_sales (grain: 1 order line)
| Kolom | Tipe | Keterangan |
|---|---|---|
| order_line_key | text | `order_id-line_no`, primary key |
| order_id, line_no | text, int | nomor sales order dan baris |
| date_key | date | tanggal order (FK dim_date) |
| customer_id / product_id / region_id | text | FK ke dimensi |
| sales_area | text | area distribusi pelanggan (denormalisasi agar query cepat) |
| sales_channel | text | General Trade / Modern Trade / E-commerce / HoReCa |
| campaign_id | text, nullable | kode promo kampanye yang dipakai (atribusi) |
| quantity | int | jumlah karton |
| unit_price | real | harga list per karton saat order |
| discount_pct | real | 0–0,6 |
| gross_revenue | real | quantity × unit_price |
| discount_amount | real | gross_revenue × discount_pct |
| net_revenue | real | gross_revenue − discount_amount |
| unit_cost | real | biaya per karton yang berlaku pada tanggal order |
| cogs | real | quantity × unit_cost |
| gross_profit | real | net_revenue − cogs |

## fct_marketing_spend (grain: kampanye × hari)
`date_key`, `campaign_id`, `marketing_channel`, `spend_idr`, `impressions`, `clicks` (impressions/clicks kosong untuk kanal offline).

## fct_inventory_monthly (grain: produk × area gudang × bulan)
`snapshot_month`, `year_month`, `warehouse_area`, `product_id`, `opening_qty`, `received_qty`, `shipped_qty`, `closing_qty` (selalu = opening + received − shipped).

## fct_sales_target (grain: bulan × area × kategori)
`year_month`, `sales_area`, `category`, `sales_target_idr`. Target 2025 = realisasi bulan yang sama di 2024 × 1,12.

## Dimensi
- **dim_product**: product_id, product_name, category, brand, list_price, current_unit_cost, list_margin_pct
- **dim_customer**: customer_id, customer_name, customer_type, region_id, sales_area, join_date, first/last_order_date, first_order_cohort, has_orders
- **dim_region**: region_id, city, province, sales_area
- **dim_campaign**: campaign_id, campaign_name, marketing_channel, target_category, start/end_date, duration_days
- **dim_date**: date_key, year, month, year_month, quarter, day_of_week, is_ramadan, is_lebaran

## Definisi metrik
- **Gross margin** = gross profit ÷ net revenue
- **ROAS** = net revenue teratribusi ÷ biaya kampanye
- **ROAS impas** = net revenue teratribusi ÷ gross profit teratribusi (ROAS minimum agar GP = biaya)
- **Profit ROI** = (GP teratribusi − biaya) ÷ biaya
- **Days of inventory** = 365 × stok rata-rata ÷ unit terjual setahun
- **RFM**: Recency = hari sejak order terakhir (snapshot 31-12-2025); Frequency & Monetary = jumlah order & net revenue 12 bulan terakhir; skor kuintil 1–5.
