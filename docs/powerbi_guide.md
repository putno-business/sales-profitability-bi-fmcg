# Panduan membangun dashboard di Power BI

## 0. Cara cepat: buka proyek yang sudah jadi (`powerbi/`)

Dashboard Power BI siap pakai sudah tersedia dalam format **Power BI Project (PBIP)**: model data (TMDL) dan report (PBIR) berupa file teks, sehingga bisa di-review lewat git.

```bash
python powerbi/prepare_powerbi_data.py   # ekspor warehouse + output analisis -> powerbi/data/*.csv
python powerbi/build_pbip.py             # generate "powerbi/NCG Dashboard.pbip"
```

1. Buka `powerbi/NCG Dashboard.pbip` di Power BI Desktop.
2. Klik **Refresh** (Home → Refresh). Data dibaca dari folder di parameter Power Query `DataFolder`. Kalau repo dipindah, jalankan ulang `build_pbip.py` atau ubah parameter itu (Transform data → Edit parameters).
3. Simpan (Ctrl+S).

Isi proyek:
- **19 tabel**: star schema (`fct_*`, `dim_*`) ditambah tabel hasil analisis (GP bridge, RFM, forecast, inventory health, inkrementalitas marketing, data tests, log kualitas data) dan tabel `_Measures`.
- **10 relasi** satu arah (many-to-one). `fct_sales_target` sengaja tanpa relasi: target dihubungkan lewat `TREATAS` di measure `Sales Target`.
- **52 measure DAX** dalam display folder: Penjualan, Year over Year, Marketing, Target, Persediaan, Pelanggan, Analisis, Kualitas Data.
- **6 halaman**: Executive Overview · Produk, Harga & Diskon · Efektivitas Marketing · Area & Pelanggan · Kesehatan Persediaan · Forecast & Kualitas Data. Slicer tahun default ke 2025. Tren bulanan dan GP bridge di halaman pertama sengaja tidak terfilter slicer tahun.
- Tema warna kustom: `NCG Dashboard.Report/StaticResources/RegisteredResources/NCG_Theme.json`.

Untuk mengubah dashboard, edit `build_pbip.py` lalu jalankan ulang. Perubahan yang dibuat langsung di Power BI Desktop akan tertimpa saat generator dijalankan lagi.

Panduan manual di bawah tetap berlaku kalau ingin membangun dari nol.

Repo ini menghasilkan warehouse SQLite (`warehouse/ncg_warehouse.db`) dan CSV siap pakai. Berikut cara membangun versi Power BI-nya. Kebanyakan lowongan Data/BI Analyst di Indonesia meminta Power BI, jadi sangat disarankan menyertakan screenshot atau file `.pbix` di portofolio.

## 1. Ambil data
Pilihan termudah: **Get Data → Text/CSV**, lalu impor tabel-tabel ini dari warehouse. Ekspor dulu dengan:
```bash
python3 -c "import sqlite3,pandas as pd; con=sqlite3.connect('warehouse/ncg_warehouse.db'); [pd.read_sql(f'select * from {t}',con).to_csv(f'outputs/powerbi_{t}.csv',index=False) for t in ['fct_sales','fct_marketing_spend','fct_inventory_monthly','fct_sales_target','dim_date','dim_product','dim_customer','dim_region','dim_campaign']]"
```
(Opsi lain: pasang SQLite ODBC driver, lalu Get Data → ODBC.)

## 2. Relasi (Model view)
| Dari (many) | Ke (one) | Kolom |
|---|---|---|
| fct_sales | dim_date | date_key |
| fct_sales | dim_product | product_id |
| fct_sales | dim_customer | customer_id |
| fct_sales | dim_region | region_id |
| fct_sales | dim_campaign | campaign_id |
| fct_marketing_spend | dim_campaign | campaign_id |
| fct_marketing_spend | dim_date | date_key |
| fct_inventory_monthly | dim_product | product_id |

Tandai `dim_date` sebagai **Date table** (ubah `date_key` ke tipe Date). Untuk `fct_sales_target` (grain bulan × area × kategori), buat relasi melalui tabel bantu `year_month` atau gunakan `TREATAS` di measure.

## 3. Measure DAX
```DAX
Net Revenue      = SUM ( fct_sales[net_revenue] )
Gross Profit     = SUM ( fct_sales[gross_profit] )
Gross Margin %   = DIVIDE ( [Gross Profit], [Net Revenue] )
Orders           = DISTINCTCOUNT ( fct_sales[order_id] )
Active Customers = DISTINCTCOUNT ( fct_sales[customer_id] )
AOV              = DIVIDE ( [Net Revenue], [Orders] )
Discount Rate %  = DIVIDE ( SUM ( fct_sales[discount_amount] ), SUM ( fct_sales[gross_revenue] ) )

Net Revenue PY   = CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( dim_date[date_key] ) )
Revenue YoY %    = DIVIDE ( [Net Revenue] - [Net Revenue PY], [Net Revenue PY] )
Gross Profit PY  = CALCULATE ( [Gross Profit], SAMEPERIODLASTYEAR ( dim_date[date_key] ) )
GP YoY %         = DIVIDE ( [Gross Profit] - [Gross Profit PY], [Gross Profit PY] )

Marketing Spend  = SUM ( fct_marketing_spend[spend_idr] )
Attributed Rev   = CALCULATE ( [Net Revenue], NOT ISBLANK ( fct_sales[campaign_id] ) )
Attributed GP    = CALCULATE ( [Gross Profit], NOT ISBLANK ( fct_sales[campaign_id] ) )
ROAS             = DIVIDE ( [Attributed Rev], [Marketing Spend] )
Profit ROI       = DIVIDE ( [Attributed GP] - [Marketing Spend], [Marketing Spend] )
Breakeven ROAS   = DIVIDE ( [Attributed Rev], [Attributed GP] )

Sales Target     = SUM ( fct_sales_target[sales_target_idr] )
Target Achievement % = DIVIDE ( [Net Revenue], [Sales Target] )
```

## 4. Halaman yang disarankan
1. **Executive Overview**: kartu KPI (Revenue, GP, GM%, YoY), tren bulanan, waterfall GP bridge (pakai visual Waterfall dengan `outputs/a_gross_profit_bridge_by_category.csv`).
2. **Product & Pricing**: margin per kategori, scatter revenue vs margin per produk, diskon band.
3. **Marketing**: tabel channel (ROAS, Breakeven ROAS, Profit ROI), tren spend vs revenue teratribusi.
4. **Region & Customer**: peta/batang pencapaian target per area, segmen RFM (`outputs/c_customer_rfm.csv`).
5. **Inventory**: watchlist stockout/overstock, days of inventory.
6. **Data Quality**: hasil test & log karantina.

Tambahkan slicer: tahun, area, kategori, channel.
