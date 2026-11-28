# Cara menaruh proyek ini di CV, LinkedIn, dan interview

> Selalu tulis bahwa ini **proyek portofolio dengan data simulasi**. Recruiter menghargai kejujuran, dan klaim "klien" atau "perusahaan" fiktif bisa merusak kredibilitas saat dicek.

## 1. Bagian "Projects" di CV (Bahasa Inggris, format ATS-friendly)

**End-to-End BI: Sales, Marketing & Profitability Optimization** | Portfolio project, simulated FMCG distributor data
*Python, SQL, Data Modeling (Star Schema), Data Testing, Dashboard* · [link GitHub] · [link dashboard]

- Built an end-to-end analytics pipeline for a simulated FMCG distributor: 9 raw sources (~52K order lines), cleaned with Python and modeled into a star schema of 5 dimension and 4 fact tables in SQL.
- Detected and resolved 23 data quality issue types (duplicates, mixed date formats, malformed prices/discounts), quarantined 281 invalid records, and enforced 60 automated data tests (unique, not-null, relationships, reconciliation).
- Decomposed a profit gap (revenue +18% vs gross profit +10%) with a gross profit bridge, identifying cost inflation (−Rp 3.49B) and a beverage margin collapse (8.2% → 2.4%) as the main drivers.
- Showed that high-ROAS trade promotions (3.2x) were unprofitable on a gross-profit basis (−48% ROI), estimated incremental impact with a difference-in-differences approach, and proposed a discount approval policy above 15%.
- Delivered an interactive dashboard, RFM segmentation (28% of customers = 80% of revenue), inventory risk watchlist, and a Q1 forecast (backtest MAPE 11.3%).

**Versi Bahasa Indonesia (jika CV berbahasa Indonesia):**
- Membangun pipeline analitik end-to-end untuk distributor FMCG simulasi: 9 sumber data mentah (±52 ribu baris order) dibersihkan dengan Python dan dimodelkan menjadi star schema (5 dimensi, 4 fakta) menggunakan SQL.
- Mendeteksi dan memperbaiki 23 jenis masalah kualitas data, mengarantina 281 record tidak valid, dan menjalankan 60 data test otomatis termasuk rekonsiliasi stok vs penjualan.
- Mengurai penyebab profit tumbuh lebih lambat dari revenue (+10% vs +18%) dengan gross profit bridge. Temuan utama: kenaikan biaya produk (−Rp 3,49 M) dan margin Beverage anjlok dari 8,2% ke 2,4%.
- Membuktikan bahwa Trade Promo dengan ROAS tinggi (3,2x) justru merugi berbasis gross profit (ROI −48%), lalu merekomendasikan approval diskon di atas 15%.
- Menyajikan dashboard interaktif, segmentasi RFM, watchlist persediaan, dan forecast Q1 (MAPE backtest 11,3%).

> Pilih 3–4 bullet yang paling relevan dengan lowongan. Untuk lowongan **Business Analyst**, utamakan bullet profit bridge dan rekomendasi. Untuk **Data/BI Analyst**, utamakan pipeline dan data quality. Untuk **Marketing Analyst**, utamakan ROAS vs profit ROI.

## 2. Headline LinkedIn
`Data Analyst | SQL · Python · Data Modeling · BI Dashboard | Turning raw data into profit insights`

## 3. Pitch 60 detik untuk interview ("ceritakan proyek kamu")
> "Saya membangun proyek BI end-to-end untuk distributor FMCG simulasi. Masalah bisnisnya: penjualan naik 18%, tapi manajemen tidak tahu kenapa profit hanya naik 10%. Saya mulai dari data mentah yang sengaja kotor, misalnya duplikat, format tanggal campur, dan diskon yang salah input. Data itu saya bersihkan, saya bangun star schema, lalu saya pasang 60 data test supaya angkanya bisa dipercaya. Dari gross profit bridge, ketemu bahwa kenaikan biaya produk memakan hampir seluruh hasil pertumbuhan volume, dan kategori Beverage nyaris tidak untung. Saya juga menemukan bahwa Trade Promo kelihatan bagus dari ROAS, tapi rugi kalau dihitung dari gross profit. Rekomendasi saya ada tiga: kebijakan approval diskon, penyesuaian harga Beverage, dan mengukur kampanye dengan profit ROI. Semuanya saya sajikan di dashboard interaktif."

## 4. Pertanyaan lanjutan yang mungkin muncul (dan jawabannya)
| Pertanyaan | Inti jawaban |
|---|---|
| Kenapa datanya simulasi? | Supaya bisa mendesain masalah bisnis dan masalah kualitas data yang realistis, dan seluruh proses bisa direproduksi. Polanya tidak saya tulis sebagai kesimpulan, tapi ditemukan lewat analisis. |
| Bagaimana kamu tahu angkanya benar? | Ada test identitas (net revenue − COGS = gross profit), test relasi antar tabel, dan rekonsiliasi gudang vs penjualan. Selisih 3.850 karton terlacak 100% ke transaksi yang dikarantina. |
| Kenapa tidak pakai model forecast yang lebih canggih? | Histori baru 24 bulan. Saya bandingkan 3 metode lewat backtest dan memilih yang errornya terkecil. Model kompleks berisiko overfit. |
| Apa keterbatasan analisis marketing-mu? | Atribusi berbasis kode promo, dan kampanye saling tumpang tindih. Estimasi DiD masih kasar, jadi saya merekomendasikan uji holdout sebelum memindahkan anggaran. |
| Apa bedanya ROAS dan profit ROI? | ROAS hanya melihat omzet. Profit ROI memperhitungkan margin dan biaya. Promo dengan diskon besar bisa ber-ROAS tinggi tapi tetap rugi. |

## 5. Menyesuaikan ke perusahaan target
- **PQM Consultants / perusahaan data:** tonjolkan pipeline ETL, star schema, dan 60 data test (§5 README).
- **PT Erela / Chateraise / FMCG & farmasi:** tonjolkan analisis produk, area, distributor, dan efektivitas campaign.
- **SIGMATECH (Business Analyst):** ceritakan proyek ini sebagai alur BA: pertanyaan bisnis → kebutuhan data → model data → aturan bisnis (business rules di data test) → rekomendasi. Data dictionary dan definisi metrik (`docs/data_dictionary.md`) adalah contoh dokumentasi requirement.
- **Surya Group / perusahaan multi-unit:** tonjolkan target vs aktual per area dan analisis biaya.

## 6. Checklist sebelum dikirim
- [ ] Upload repo ke GitHub (publik). README langsung tampil sebagai halaman depan proyek.
- [ ] Bagikan link dashboard (atur akses agar bisa dibuka recruiter) atau screenshot di README.
- [ ] (Sangat disarankan) Rebuild dashboard di **Power BI** mengikuti `docs/powerbi_guide.md`, lalu tambahkan screenshot-nya.
- [ ] Tambahkan proyek ke LinkedIn → Featured, dengan 1 gambar (GP bridge atau dashboard).
- [ ] Latih pitch 60 detik sampai lancar tanpa membaca.
