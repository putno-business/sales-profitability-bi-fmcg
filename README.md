# End-to-End Business Intelligence: Sales, Marketing & Profitability Optimization

**PT Nusantara Consumer Goods (NCG)**: studi kasus distributor FMCG dengan 8 area distribusi di Indonesia

> ⚠️ **Data simulasi.** Perusahaan, pelanggan, produk, dan semua angka di repo ini **fiktif**. Data dibuat dengan `etl/00_generate_raw_data.py` (seed tetap, hasilnya bisa direproduksi) untuk keperluan portofolio. Ini bukan data milik perusahaan mana pun.

**Peran yang disimulasikan:** Data Analyst / BI Analyst
**Tools:** Python (pandas, NumPy, Matplotlib) · SQL (SQLite, window functions, CTE) · Data modeling (star schema) · Data testing ala dbt (`schema.yml`) · Dashboard interaktif (d3.js) · siap diimpor ke Power BI

---

## 1. Ringkasan eksekutif

Revenue NCG tumbuh **+18,0%** pada 2025 (Rp 69,61 M → Rp 82,13 M), tetapi gross profit hanya tumbuh **+10,3%** (Rp 14,92 M → Rp 16,46 M). Akibatnya gross margin turun dari **21,4% ke 20,0%**.

| # | Temuan | Bukti |
|---|---|---|
| 1 | **Kenaikan biaya produk menggerus profit.** COGS per unit naik dan mengurangi GP sebesar Rp 3,49 M, lebih besar daripada tambahan dari kenaikan harga (Rp 2,59 M). | Gross profit bridge (§6.1) |
| 2 | **Beverage, kategori omzet ke-2 terbesar, nyaris tidak menghasilkan profit.** Harga rata-rata naik 3,0%, biaya naik 10,0%, margin turun 8,2% → 2,4%, dan GP anjlok −65,9%. | `q03_category_profitability.sql` |
| 3 | **Diskon besar menipiskan margin.** Margin turun dari 25,3% (diskon < 5%) ke 12,8% (diskon ≥ 20%). Ada 2.649 order line yang merugi, dan semuanya berdiskon ≥ 5%. | `q05_discount_bands.sql` |
| 4 | **ROAS tinggi belum tentu untung.** Trade Promo punya ROAS 3,2x, tetapi gross profit teratribusinya tidak menutup biaya (profit ROI −48%). Estimasi inkremental menunjukkan promo menambah revenue sekitar Rp 1,39 M, tetapi GP inkrementalnya justru −Rp 0,55 M karena diskon ikut dinikmati penjualan yang tetap akan terjadi tanpa promo. | `q08` + difference-in-differences (§6.4) |
| 5 | **Pertumbuhan tidak merata.** Sulawesi (+43,8% YoY, 128% target) dan Jawa Timur (+38,9%, 124%) melampaui target. Sumatera hanya tumbuh +3,9% (91% target). | `q06_area_growth_target.sql` |
| 6 | **Revenue sangat terkonsentrasi.** 28% pelanggan menghasilkan 80% revenue 2025. Segmen *Champions* (996 pelanggan) menyumbang 75% revenue 12 bulan terakhir. 352 pelanggan *At Risk* masih bernilai Rp 4,02 M per tahun. | RFM (§6.5) |
| 7 | **Persediaan tidak seimbang.** Produk *hero* (Mie Instan Goreng, Sabun Mandi Batang, Teh Melati Botol) hanya punya stok ±16–19 hari dan sering menipis. Sebaliknya, 9 produk punya stok > 180 hari senilai Rp 0,49 M. | `q09_inventory_health.sql` |
| 8 | **Selisih stok gudang vs penjualan = 3.850 karton**, dan 100% bisa dilacak ke 281 transaksi yang dikarantina ETL. Barangnya sudah keluar gudang, tetapi record penjualannya tidak valid. | Test rekonsiliasi (§5) |

**Forecast Q1-2026:** Rp 23,35 M (+14% vs Q1-2025), dengan puncak di Februari menjelang Ramadan. MAPE backtest metode terpilih: 11,3%.

---

## 2. Latar belakang & pertanyaan bisnis

NCG mendistribusikan 100 SKU (Food, Beverage, Personal Care, Home Care, Baby Care) ke 5.000 pelanggan terdaftar melalui 4 channel: General Trade, Modern Trade, E-commerce, dan HoReCa. Manajemen melihat penjualan naik, tetapi belum tahu apakah profit ikut naik dan apa penyebabnya.

Pertanyaan yang dijawab:

1. Revenue naik, apakah profit juga naik? Faktor apa yang menggerakkan perubahan profit?
2. Produk/kategori mana yang omzetnya besar tetapi marginnya tipis?
3. Apakah diskon benar-benar menguntungkan?
4. Channel marketing mana yang menghasilkan **profit**, bukan hanya omzet?
5. Area mana yang tumbuh dan mana yang gagal mencapai target?
6. Pelanggan mana yang paling bernilai, dan siapa yang berisiko hilang?
7. Produk mana yang berisiko kehabisan stok atau menumpuk di gudang?
8. Berapa proyeksi penjualan kuartal berikutnya?

---

## 3. Arsitektur

```mermaid
flowchart LR
    A[9 file mentah CSV<br/>orders, products, customers,<br/>regions, cost history, campaigns,<br/>marketing spend, inventory, targets] --> B[01_clean_and_load.py<br/>deteksi & perbaiki 23 jenis masalah<br/>karantina baris tak valid]
    B --> C[(Staging stg_*<br/>SQLite warehouse)]
    C --> D[02_build_models.py<br/>models/*.sql]
    D --> E[(Star schema<br/>5 dimensi · 4 fakta · 2 mart)]
    E --> F[03_run_tests.py<br/>60 data tests]
    E --> G[analysis/sql q01–q10<br/>+ run_analysis.py]
    G --> H[Dashboard interaktif<br/>+ grafik + rekomendasi]
```

## 4. Model data (star schema)

```mermaid
erDiagram
    fct_sales }o--|| dim_date : date_key
    fct_sales }o--|| dim_customer : customer_id
    fct_sales }o--|| dim_product : product_id
    fct_sales }o--|| dim_region : region_id
    fct_sales }o--o| dim_campaign : campaign_id
    fct_marketing_spend }o--|| dim_campaign : campaign_id
    fct_marketing_spend }o--|| dim_date : date_key
    fct_inventory_monthly }o--|| dim_product : product_id
    dim_customer }o--|| dim_region : region_id
    fct_sales {
        text order_line_key PK
        text date_key FK
        int quantity
        real net_revenue
        real cogs
        real gross_profit
    }
```

| Tabel | Grain | Baris |
|---|---|---|
| `fct_sales` | 1 order line | 50.919 |
| `fct_marketing_spend` | 1 kampanye × 1 hari | 2.261 |
| `fct_inventory_monthly` | produk × area × bulan | 19.200 |
| `fct_sales_target` | bulan × area × kategori | 960 |
| `dim_customer` / `dim_product` / `dim_region` / `dim_campaign` / `dim_date` | 1 entitas | 5.000 / 100 / 30 / 60 / 731 |
| `mart_target_vs_actual`, `mart_campaign_performance` | agregat siap pakai | 960 / 60 |

COGS dihitung dari **riwayat biaya produk** (`stg_product_cost_history`) sesuai tanggal order, bukan dari biaya terkini. Inilah yang memungkinkan analisis dampak kenaikan biaya.

---

## 5. Kualitas data

Data mentah sengaja dibuat "kotor" agar menyerupai ekspor ERP/marketplace sungguhan. Semua temuan tercatat di [`reports/data_quality_log.csv`](reports/data_quality_log.csv).

| Masalah | Baris | Tindakan |
|---|---|---|
| Transaksi duplikat persis | 614 | dihapus |
| Format tanggal campur (`2024-03-05`, `05/03/2024`, `05 Mar 2024`) | 15.219 | diparse ke ISO |
| Diskon tersimpan sebagai persen utuh (`12` = 12%) | 959 | dibagi 100 |
| Harga berupa teks `"Rp 125.000"` | 768 | dikonversi ke angka |
| `product_id` huruf kecil/berspasi | 512 | trim + upper |
| `customer_id` kosong, bisa dipulihkan dari baris lain di order yang sama | 293 | dipulihkan |
| Qty ≤ 0, diskon > 60%, produk tak terdaftar, customer tak terpulihkan | 281 | **dikarantina** (tidak dihapus diam-diam) |
| Kategori produk beda ejaan (`Beverages`, `personal care`, `Bayi`, …) | 15 | standarisasi |
| Tipe pelanggan tidak baku (`GT`, `MT`, `Horeca`, …) | 300 | mapping |
| Stok akhir negatif / tidak konsisten | 95 | dihitung ulang |

**60 data tests** ([`tests/schema.yml`](tests/schema.yml) + [`tests/singular/`](tests/singular)): 58 lulus, 2 warning yang disengaja, 0 gagal.
- *Generic tests*: `unique`, `not_null`, `relationships`, `accepted_values`, `expression_is_true` (mis. `net_revenue − cogs = gross_profit`), `unique_combination_of_columns`.
- *Singular tests*: rekonsiliasi gudang vs penjualan, order kampanye di luar periode, channel vs tipe pelanggan, penjualan > barang keluar.
- **Warning 1:** 11 pelanggan terdaftar tanpa tanggal join dan tanpa transaksi.
- **Warning 2:** rekonsiliasi gudang vs penjualan berselisih 3.850 karton, dan seluruhnya berasal dari baris yang dikarantina. Selisih ini sengaja tidak "ditutupi". Masalahnya diangkat sebagai temuan untuk tim finance.

---

## 6. Analisis & temuan

### 6.1 Revenue vs profitability
![Tren bulanan](outputs/charts/01_monthly_revenue_profit.png)
![GP bridge](outputs/charts/03_gross_profit_bridge.png)

Perubahan gross profit 2024 → 2025 diurai per produk menjadi 4 faktor yang jumlahnya tepat sama dengan selisih GP:
`ΔGP = volume & mix + efek harga + efek diskon + efek biaya`
→ +1,92 M + 2,59 M + 0,52 M − 3,49 M = **+1,54 M**

### 6.2 Kategori & produk
![Margin kategori](outputs/charts/02_category_margin.png)

Lima produk omzet terbesar mencakup tiga produk Beverage (Air Mineral 600ml, Minuman Jeruk Ekonomis, Kopi Susu Kaleng) dengan margin 1–6%. *Minuman Jeruk Ekonomis* ada di peringkat revenue #4, tetapi peringkat profitnya **#76**.

### 6.3 Diskon
![Diskon vs margin](outputs/charts/04_discount_vs_margin.png)

### 6.4 Efektivitas marketing
![Profit ROI](outputs/charts/05_marketing_profit_roi.png)

| Channel | ROAS | ROAS impas | Profit ROI | Revenue inkremental* | GP inkremental* |
|---|---|---|---|---|---|
| TikTok Ads | 1,94x | 3,58x | −46% | +Rp 146 jt | +Rp 52 jt |
| Trade Promo | 3,19x | 6,16x | −48% | +Rp 1,39 M | −Rp 551 jt |
| In-store Display | 3,14x | 8,30x | −62% | −Rp 335 jt | −Rp 44 jt |
| Meta Ads | 1,36x | 4,95x | −72% | −Rp 263 jt | −Rp 101 jt |
| Google Ads | 0,66x | 4,61x | −86% | −Rp 14 jt | −Rp 5 jt |

\* Estimasi **difference-in-differences**: segmen target (channel & kategori yang dibidik) dibandingkan dengan segmen kontrol (kategori sama, channel tidak dibidik) pada periode sebelum vs selama kampanye. Kampanye sering tumpang tindih, jadi estimasi ini kasar. Rekomendasinya adalah **uji holdout** (wilayah/toko kontrol) sebelum memindahkan anggaran besar.

### 6.5 Area & pelanggan
![Area](outputs/charts/06_area_target_achievement.png)
![RFM](outputs/charts/07_rfm_segments.png)

### 6.6 Forecast
![Forecast](outputs/charts/08_forecast.png)

| Metode (backtest Okt–Des 2025) | MAPE |
|---|---|
| **Seasonal Naive × Growth** (dipilih) | **11,3%** |
| Moving Average 3 bulan | 11,5% |
| Seasonal Naive | 14,7% |

Selisih metode terpilih dengan moving average sangat tipis. Dengan histori baru 24 bulan, model yang lebih kompleks (SARIMA/Prophet) berisiko *overfit*. Forecast perlu dievaluasi ulang setiap bulan.

---

## 7. Rekomendasi

1. **Beverage:** naikkan harga secara selektif pada SKU hero dan renegosiasi biaya dengan pemasok. Targetkan margin kembali ke level 2024 (±8%).
2. **Kebijakan diskon:** batasi diskon maksimal 15% tanpa approval, dan wajibkan approval manajer di atas itu.
3. **Trade Promo & In-store Display:** ukur dengan *profit ROI*, bukan ROAS. Hentikan kampanye yang rugi, terutama di Beverage, lalu uji ulang dalam skala kecil dengan holdout.
4. **Digital:** kurangi anggaran Google Ads. Jangan pindahkan anggaran besar ke kanal lain dulu, karena estimasi profit inkremental semua kanal masih negatif; uji dalam skala kecil dengan holdout.
5. **Area:** tambah kapasitas sales/distribusi di Jawa Timur & Sulawesi, dan lakukan diagnosis penyebab stagnasi di Sumatera.
6. **Retensi:** jalankan program win-back untuk 352 pelanggan *At Risk* (kunjungan sales + penawaran khusus).
7. **Persediaan:** naikkan safety stock produk hero menjelang Ramadan, dan cuci gudang 9 SKU overstock (bundling atau transfer antar-area).
8. **Kualitas data:** tindak lanjuti 281 transaksi yang dikarantina bersama finance, lalu pasang validasi input di ERP (qty > 0, diskon ≤ 60%, product_id wajib valid).

---

## 8. Cara menjalankan

```bash
pip install -r requirements.txt
bash run_pipeline.sh        # generate → clean → model → test → analysis (± 1 menit)
```

Output: `warehouse/ncg_warehouse.db` (buka dengan DBeaver/DB Browser for SQLite), `outputs/*.csv`, `outputs/charts/*.png`, `reports/*.csv`.
Ingin memakai **Power BI**? Lihat [`docs/powerbi_guide.md`](docs/powerbi_guide.md): relasi tabel dan measure DAX sudah disiapkan.

## 9. Struktur repo

```
├── etl/
│   ├── 00_generate_raw_data.py   # dataset simulasi + injeksi masalah kualitas data
│   ├── 01_clean_and_load.py      # cleaning, karantina, load staging
│   ├── 02_build_models.py        # menjalankan models/*.sql (ala dbt run)
│   └── 03_run_tests.py           # menjalankan tests/schema.yml (ala dbt test)
├── models/                       # 11 model SQL: dim_*, fct_*, mart_*
├── tests/                        # schema.yml + singular tests
├── analysis/
│   ├── sql/q01–q10*.sql          # 10 pertanyaan bisnis dalam SQL
│   ├── run_analysis.py           # GP bridge, DiD, RFM, forecast, grafik
│   └── export_dashboard_data.py
├── outputs/                      # hasil query, grafik, data dashboard
├── reports/                      # data quality log & hasil test
├── docs/                         # panduan Power BI, data dictionary
├── powerbi/                      # proyek Power BI (PBIP): generator, model TMDL, report PBIR
└── data/raw/                     # data mentah (kotor)
```

## 10. Keterbatasan

- Data simulasi: pola bisnis dirancang realistis, tetapi bukan perilaku pasar sungguhan.
- Atribusi kampanye berbasis kode promo (*last-touch*) dan estimasi DiD masih kasar. Kausalitas perlu diuji dengan eksperimen.
- Histori 24 bulan membatasi model forecast musiman.
- Tidak ada biaya logistik/operasional, jadi profit yang dianalisis adalah **gross profit**, bukan net profit.
