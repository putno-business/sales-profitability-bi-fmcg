"""
00_generate_raw_data.py
-----------------------
Membuat dataset SIMULASI untuk perusahaan fiktif "PT Nusantara Consumer Goods" (NCG),
distributor barang konsumen (FMCG) dengan 8 area distribusi di Indonesia.

Semua nama perusahaan, pelanggan, produk, dan angka di sini FIKTIF.

Dataset sengaja dibuat "kotor" (seperti data ERP/marketplace di dunia nyata):
  - transaksi duplikat, customer_id kosong, format tanggal campur
  - diskon tersimpan sebagai persen utuh (12) bukan pecahan (0.12)
  - harga tersimpan sebagai teks "Rp 125.000"
  - kategori produk dengan ejaan berbeda, ID huruf kecil / berspasi
  - stok akhir negatif (error sinkronisasi), baris inventory ganda
Masalah-masalah ini dideteksi & diperbaiki di 01_clean_and_load.py

Output: data/raw/*.csv (8 tabel mentah)
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

MONTHS = pd.period_range("2024-01", "2025-12", freq="M")
N_MONTHS = len(MONTHS)

# ---------------------------------------------------------------- regions (30)
REGION_SPEC = {
    "Jabodetabek": [("Jakarta Pusat", "DKI Jakarta"), ("Jakarta Selatan", "DKI Jakarta"),
                    ("Jakarta Barat", "DKI Jakarta"), ("Jakarta Timur", "DKI Jakarta"),
                    ("Jakarta Utara", "DKI Jakarta"), ("Bogor", "Jawa Barat"), ("Depok", "Jawa Barat"),
                    ("Tangerang", "Banten"), ("Bekasi", "Jawa Barat")],
    "Jawa Barat": [("Bandung", "Jawa Barat"), ("Cirebon", "Jawa Barat"),
                   ("Tasikmalaya", "Jawa Barat"), ("Sukabumi", "Jawa Barat")],
    "Jawa Tengah & DIY": [("Semarang", "Jawa Tengah"), ("Surakarta", "Jawa Tengah"),
                          ("Yogyakarta", "DI Yogyakarta"), ("Purwokerto", "Jawa Tengah")],
    "Jawa Timur": [("Surabaya", "Jawa Timur"), ("Malang", "Jawa Timur"),
                   ("Kediri", "Jawa Timur"), ("Jember", "Jawa Timur")],
    "Sumatera": [("Medan", "Sumatera Utara"), ("Palembang", "Sumatera Selatan"),
                 ("Pekanbaru", "Riau"), ("Padang", "Sumatera Barat")],
    "Kalimantan": [("Balikpapan", "Kalimantan Timur"), ("Banjarmasin", "Kalimantan Selatan")],
    "Sulawesi": [("Makassar", "Sulawesi Selatan"), ("Manado", "Sulawesi Utara")],
    "Bali & Nusa Tenggara": [("Denpasar", "Bali")],
}
# pertumbuhan tahunan tersembunyi per area (yang nanti harus "ditemukan" analis)
AREA_GROWTH = {"Jabodetabek": 1.03, "Jawa Barat": 1.10, "Jawa Tengah & DIY": 1.12,
               "Jawa Timur": 1.32, "Sumatera": 0.92, "Kalimantan": 1.15,
               "Sulawesi": 1.38, "Bali & Nusa Tenggara": 1.08}
AREAS = list(REGION_SPEC)

regions = []
i = 1
for area, cities in REGION_SPEC.items():
    for city, prov in cities:
        regions.append({"region_id": f"R{i:02d}", "city": city, "province": prov, "sales_area": area})
        i += 1
regions = pd.DataFrame(regions)
city_weight = np.where(regions.sales_area == "Jabodetabek", 1.6, 1.0)
city_weight = np.where(regions.city.isin(["Surabaya", "Bandung", "Medan", "Makassar", "Semarang"]), 1.8, city_weight)

# ---------------------------------------------------------------- products (100)
CATS = {
    "Food": (25, ["Rasa Nusa", "Gurih Kita"], (80_000, 350_000), (0.22, 0.30), 1.06, 1.03,
             ["Mie Instan Goreng", "Mie Instan Kuah Soto", "Biskuit Kelapa", "Wafer Cokelat", "Kecap Manis",
              "Saus Sambal", "Kerupuk Udang", "Sarden Kaleng", "Minyak Goreng 2L", "Gula Pasir 1kg",
              "Tepung Terigu", "Bumbu Rendang", "Kacang Atom", "Roti Tawar Kemasan", "Selai Srikaya"]),
    "Beverage": (25, ["Segar Alam", "Kopi Lereng"], (60_000, 250_000), (0.15, 0.22), 1.09, 1.02,
                 ["Air Mineral 600ml", "Teh Melati Botol", "Kopi Susu Kaleng", "Minuman Jeruk", "Susu UHT Cokelat",
                  "Kopi Sachet 3in1", "Teh Celup", "Minuman Isotonik", "Sirup Cocopandan", "Jus Jambu"]),
    "Personal Care": (20, ["Ayu Bersih", "Wangi Pagi"], (150_000, 600_000), (0.35, 0.48), 1.03, 1.04,
                      ["Sabun Mandi Batang", "Sampo Lidah Buaya", "Pasta Gigi Herbal", "Deodoran Roll On",
                       "Sabun Cair", "Losion Tubuh", "Sikat Gigi", "Pembersih Wajah", "Minyak Rambut", "Bedak Tabur"]),
    "Home Care": (18, ["Kilau Rumah", "Bersih Jaya"], (100_000, 400_000), (0.28, 0.38), 1.04, 1.04,
                  ["Deterjen Bubuk", "Sabun Cuci Piring", "Pewangi Pakaian", "Pembersih Lantai",
                   "Pembersih Kaca", "Obat Nyamuk Bakar", "Pemutih Pakaian", "Tisu Dapur", "Kantong Sampah"]),
    "Baby Care": (12, ["Si Kecil"], (200_000, 700_000), (0.30, 0.40), 1.03, 1.04,
                  ["Popok Bayi M", "Popok Bayi L", "Tisu Basah Bayi", "Minyak Telon", "Sabun Bayi", "Bedak Bayi"]),
}
products, cost_hist = [], []
for cat, (n, brands, (pmin, pmax), (mmin, mmax), cost_infl, price_infl, items) in CATS.items():
    code = cat[0] if cat != "Baby Care" else "K"
    if cat == "Home Care":
        code = "H"
    if cat == "Personal Care":
        code = "C"
    for k in range(n):
        pid = f"P{code}{k + 1:02d}"
        item = items[k % len(items)]
        variant = ["", " Ekonomis", " Jumbo", " Premium"][k // len(items) % 4]
        size = rng.choice(["12x", "24x", "36x", "48x"])
        price24 = round(rng.uniform(pmin, pmax) / 500) * 500
        margin24 = rng.uniform(mmin, mmax)
        cost24 = round(price24 * (1 - margin24) / 100) * 100
        price25 = round(price24 * price_infl / 500) * 500
        cost25 = round(cost24 * cost_infl * rng.uniform(0.99, 1.01) / 100) * 100
        products.append({"product_id": pid, "product_name": f"{item}{variant} (karton {size})",
                         "category": cat, "brand": brands[k % len(brands)],
                         "list_price_2024": price24, "list_price": price25, "launch_date": "2022-01-01"})
        cost_hist.append({"product_id": pid, "effective_from": "2024-01-01", "effective_to": "2024-12-31", "unit_cost": cost24})
        cost_hist.append({"product_id": pid, "effective_from": "2025-01-01", "effective_to": "2099-12-31", "unit_cost": cost25})
products = pd.DataFrame(products)
cost_hist = pd.DataFrame(cost_hist)

pw = rng.lognormal(0, 0.8, len(products))
HEROES = {"PB01": 7.0, "PB02": 6.0, "PB03": 5.0, "PF01": 5.0, "PC01": 2.5}
for pid, mult in HEROES.items():
    pw[products.product_id == pid] *= mult
SLOW = list(rng.choice(products.product_id[~products.product_id.isin(HEROES)], 10, replace=False))
pw[products.product_id.isin(SLOW)] *= 0.06
products["_w"] = pw

# ---------------------------------------------------------------- customers (5000)
N_CUST = 5000
TYPES = ["General Trade", "Modern Trade", "E-commerce", "HoReCa"]
ctype = rng.choice(TYPES, N_CUST, p=[0.55, 0.20, 0.15, 0.10])
creg = rng.choice(regions.region_id, N_CUST, p=city_weight / city_weight.sum())
PREFIX = {"General Trade": ["Toko", "Warung", "UD", "Grosir", "Agen"],
          "Modern Trade": ["Minimarket", "Swalayan", "Supermarket"],
          "E-commerce": ["Online Shop", "Official Store", "Reseller"],
          "HoReCa": ["Hotel", "Resto", "Kafe", "Katering"]}
WORDS = ["Sumber Rejeki", "Maju Jaya", "Berkah", "Sinar Abadi", "Sentosa", "Makmur", "Mitra Usaha", "Barokah",
         "Harapan", "Sejahtera", "Lancar", "Mandiri", "Cahaya", "Mulia", "Bintang", "Anugerah", "Rizki", "Amanah",
         "Nusantara", "Indah", "Jaya Abadi", "Sumber Makmur", "Tiga Saudara", "Kencana", "Murni"]
names = [f"{rng.choice(PREFIX[t])} {rng.choice(WORDS)} {rng.integers(1, 99)}" for t in ctype]
join = np.where(rng.random(N_CUST) < 0.72,
                pd.to_datetime("2021-01-01") + pd.to_timedelta(rng.integers(0, 1090, N_CUST), unit="D"),
                pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 700, N_CUST), unit="D"))
customers = pd.DataFrame({"customer_id": [f"C{k:05d}" for k in range(1, N_CUST + 1)],
                          "customer_name": names, "customer_type": ctype, "region_id": creg,
                          "join_date": pd.to_datetime(join).strftime("%Y-%m-%d")})
cw = rng.lognormal(0, 1.0, N_CUST)
churn_month = np.full(N_CUST, 999)
churners = rng.random(N_CUST) < 0.13
churn_month[churners] = rng.integers(6, 21, churners.sum())  # berhenti order antara Jul-2024 s/d Sep-2025

# ---------------------------------------------------------------- campaigns
CAMP_CH = {"Meta Ads": (14, (0.4e6, 1.2e6), 0.22, ["E-commerce"], 0.05),
           "Google Ads": (12, (0.4e6, 1.1e6), 0.15, ["E-commerce"], 0.05),
           "TikTok Ads": (12, (0.3e6, 0.9e6), 0.40, ["E-commerce"], 0.05),
           "Trade Promo": (12, (3.0e6, 8.0e6), 0.45, ["General Trade", "Modern Trade"], 0.13),
           "In-store Display": (10, (2.0e6, 5.0e6), 0.04, ["Modern Trade"], 0.03)}
camps, cid = [], 1
for ch, (n, (smin, smax), lift, chans, disc) in CAMP_CH.items():
    for _ in range(n):
        start = pd.Timestamp("2024-01-08") + pd.Timedelta(days=int(rng.integers(0, 680)))
        dur = int(rng.integers(14, 61))
        if ch == "Trade Promo":
            tgt = rng.choice(["Beverage", "Beverage", "Food", "Home Care", "Personal Care", "All"])
        else:
            tgt = rng.choice(["All", "Personal Care", "Baby Care", "Beverage", "Food", "Home Care"])
        camps.append({"campaign_id": f"CMP{cid:03d}", "campaign_name": f"{ch} - {tgt} #{cid}",
                      "marketing_channel": ch, "target_category": tgt, "start_date": start,
                      "end_date": start + pd.Timedelta(days=dur - 1), "daily_budget": rng.uniform(smin, smax),
                      "_lift": lift * rng.uniform(0.6, 1.4), "_chans": chans, "_disc": disc})
        cid += 1
camps = pd.DataFrame(camps)

# ---------------------------------------------------------------- orders
SEASON = {"2024-01": .92, "2024-02": .95, "2024-03": 1.25, "2024-04": 1.05, "2024-05": .90, "2024-06": .95,
          "2024-07": .97, "2024-08": 1.0, "2024-09": .98, "2024-10": 1.0, "2024-11": 1.05, "2024-12": 1.15,
          "2025-01": .95, "2025-02": 1.22, "2025-03": 1.18, "2025-04": .88, "2025-05": .92, "2025-06": .96,
          "2025-07": .98, "2025-08": 1.0, "2025-09": .99, "2025-10": 1.02, "2025-11": 1.06, "2025-12": 1.16}
BASE_RATE = {"General Trade": 0.12, "Modern Trade": 0.45, "E-commerce": 0.18, "HoReCa": 0.15}
cust_area = customers.region_id.map(regions.set_index("region_id").sales_area)
join_period = pd.to_datetime(customers.join_date).dt.to_period("M")

lam = np.zeros((N_CUST, N_MONTHS))
for m, per in enumerate(MONTHS):
    growth = np.array([AREA_GROWTH[a] ** (m / 12) for a in cust_area])
    active = (join_period <= per).values & (m < churn_month)
    lam[:, m] = np.array([BASE_RATE[t] for t in ctype]) * cw * SEASON[str(per)] * growth * active
TARGET_ORDERS = 15_600
lam *= TARGET_ORDERS / lam.sum()

CAT_AFFINITY = {"General Trade": {"Food": 1.3, "Beverage": 1.3, "Personal Care": 0.9, "Home Care": 1.0, "Baby Care": 0.6},
                "Modern Trade": {"Food": 1.0, "Beverage": 1.1, "Personal Care": 1.1, "Home Care": 1.0, "Baby Care": 1.2},
                "E-commerce": {"Food": 0.6, "Beverage": 0.6, "Personal Care": 1.6, "Home Care": 0.9, "Baby Care": 1.8},
                "HoReCa": {"Food": 1.6, "Beverage": 1.8, "Personal Care": 0.4, "Home Care": 0.8, "Baby Care": 0.1}}
DISC_RANGE = {"General Trade": (0.0, 0.05), "Modern Trade": (0.06, 0.12), "E-commerce": (0.03, 0.10), "HoReCa": (0.02, 0.06)}
QTY_MEAN = {"General Trade": 6, "Modern Trade": 18, "E-commerce": 4, "HoReCa": 8}

prod_probs = {}
for t in TYPES:
    w = products._w * products.category.map(CAT_AFFINITY[t])
    prod_probs[t] = (w / w.sum()).values
cost_lookup = cost_hist.assign(year=lambda d: d.effective_from.str[:4]).set_index(["product_id", "year"]).unit_cost

lines = []
oid = 1
for m, per in enumerate(MONTHS):
    mstart, days = per.start_time, per.days_in_month
    n_orders = rng.poisson(lam[:, m])
    for c in np.nonzero(n_orders)[0]:
        t = ctype[c]
        for _ in range(n_orders[c]):
            odate = mstart + pd.Timedelta(days=int(rng.integers(0, days)))
            # kampanye aktif yang relevan dengan channel pelanggan
            act = camps[(camps.start_date <= odate) & (camps.end_date >= odate) & camps._chans.apply(lambda x: t in x)]
            camp = act.iloc[rng.integers(len(act))] if len(act) and rng.random() < 0.55 else None
            nl = min(1 + rng.poisson(2.2), 8)
            pidx = rng.choice(len(products), nl, replace=False, p=prod_probs[t])
            for ln, p in enumerate(pidx, start=1):
                prod = products.iloc[p]
                disc = rng.uniform(*DISC_RANGE[t])
                if t == "Modern Trade" and cw[c] > 3:  # key account negosiasi diskon lebih besar
                    disc += 0.05
                cmp_id = None
                if camp is not None and (camp.target_category in ("All", prod.category)):
                    cmp_id = camp.campaign_id
                    disc += camp._disc * rng.uniform(0.85, 1.15)
                qty = max(1, int(rng.lognormal(np.log(QTY_MEAN[t]), 0.6) * (1 + 1.2 * disc)))
                if qty >= 30:
                    disc += 0.03
                price = prod.list_price_2024 if per.year == 2024 else prod.list_price
                lines.append((f"SO{per.year}{oid:06d}", ln, odate, customers.customer_id[c], prod.product_id, t,
                              qty, price, round(min(disc, 0.35), 4), cmp_id))
            oid += 1

orders = pd.DataFrame(lines, columns=["order_id", "line_no", "order_date", "customer_id", "product_id",
                                      "sales_channel", "quantity", "unit_price", "discount_pct", "campaign_id"])

# campaign lift: tambahan order selama kampanye (dibuat ulang lewat duplikasi order pelanggan yang sesuai)
extra = []
tagged_groups = {k: g for k, g in orders[orders.campaign_id.notna()].groupby("order_id")}
for _, cp in camps.iterrows():
    tagged_orders = orders.loc[orders.campaign_id == cp.campaign_id, "order_id"].unique()
    n_extra = int(len(tagged_orders) * cp._lift)
    if n_extra == 0:
        continue
    pick = rng.choice(tagged_orders, n_extra, replace=True)
    for o in pick:
        g = tagged_groups[o]
        src = g[g.campaign_id == cp.campaign_id].copy()
        new_id = f"SO{src.order_date.iloc[0].year}{oid:06d}"
        oid += 1
        newdate = cp.start_date + pd.Timedelta(days=int(rng.integers(0, (cp.end_date - cp.start_date).days + 1)))
        src["order_id"], src["order_date"] = new_id, newdate
        eligible = np.nonzero(np.isin(ctype, cp._chans) & (lam[:, newdate.month - 1 + 12 * (newdate.year - 2024)] > 0))[0]
        ci = rng.choice(eligible)
        src["customer_id"], src["sales_channel"] = customers.customer_id[ci], ctype[ci]
        src["line_no"] = range(1, len(src) + 1)
        extra.append(src)
orders = pd.concat([orders] + extra, ignore_index=True)
orders["order_id"] = orders.order_id.str[:2] + orders.order_date.dt.year.astype(str) + orders.order_id.str[6:]
orders = orders.sort_values(["order_date", "order_id", "line_no"]).reset_index(drop=True)
clean_orders = orders.copy()   # versi bersih (ground truth) untuk inventory & target

# ---------------------------------------------------------------- marketing daily spend
mk = []
for _, cp in camps.iterrows():
    for d in pd.date_range(cp.start_date, cp.end_date):
        spend = cp.daily_budget * rng.uniform(0.8, 1.2)
        digital = cp.marketing_channel.endswith("Ads")
        cpm = {"Meta Ads": 18_000, "Google Ads": 25_000, "TikTok Ads": 14_000}.get(cp.marketing_channel, None)
        imp = int(spend / cpm * 1000 * rng.uniform(0.85, 1.15)) if digital else None
        clk = int(imp * rng.uniform(0.008, 0.025)) if digital else None
        mk.append({"spend_date": d, "campaign_id": cp.campaign_id, "marketing_channel": cp.marketing_channel,
                   "spend_idr": round(spend, -3), "impressions": imp, "clicks": clk})
marketing = pd.DataFrame(mk)
campaign_master = camps[["campaign_id", "campaign_name", "marketing_channel", "target_category", "start_date", "end_date"]].copy()

# ---------------------------------------------------------------- inventory monthly snapshot (100 x 8 x 24)
co = clean_orders.merge(customers[["customer_id", "region_id"]], on="customer_id").merge(regions[["region_id", "sales_area"]], on="region_id")
co["month"] = co.order_date.dt.to_period("M")
demand = co.groupby(["product_id", "sales_area", "month"]).quantity.sum()
COVER = {p: 1.3 for p in products.product_id}
for p in SLOW:
    COVER[p] = 6.0
for p in ["PB01", "PB02", "PF01", "PC01"]:
    COVER[p] = 0.55
inv = []
for p in products.product_id:
    for a in AREAS:
        d = np.array([demand.get((p, a, per), 0) for per in MONTHS], dtype=float)
        avg = max(d.mean(), 2)
        opening = round(COVER[p] * avg + (40 if p in SLOW else 0))
        for m, per in enumerate(MONTHS):
            fc = (d[m - 1] if m else avg) * rng.uniform(0.85, 1.15)
            target_stock = COVER[p] * fc + d[m]  # stok yang ingin tersedia selama bulan berjalan
            received = max(0, round(target_stock - opening))
            if p in SLOW:
                received = int(rng.integers(0, 6)) * (m % 3 == 0)  # tetap dikirim walau tak laku
            shipped = int(d[m])
            if opening + received < shipped:  # pengiriman darurat agar tidak minus
                received = shipped - opening
            closing = opening + received - shipped
            inv.append({"snapshot_month": per.end_time.strftime("%Y-%m-%d"), "warehouse_area": a, "product_id": p,
                        "opening_qty": int(opening), "received_qty": int(received),
                        "shipped_qty": shipped, "closing_qty": int(closing)})
            opening = closing
inventory = pd.DataFrame(inv)

# ---------------------------------------------------------------- sales targets (month x area x category)
co = co.merge(products[["product_id", "category"]], on="product_id")
co["net"] = co.quantity * co.unit_price * (1 - co.discount_pct)
act = co.groupby(["month", "sales_area", "category"]).net.sum()
tg = []
for per in MONTHS:
    for a in AREAS:
        for cat in CATS:
            if per.year == 2024:
                base = act.get((per, a, cat), 0) * rng.uniform(0.93, 1.07)
            else:  # target 2025 = realisasi 2024 bulan yang sama x 1.12 (asumsi pertumbuhan 12% dari manajemen)
                base = act.get((pd.Period(f"2024-{per.month:02d}", "M"), a, cat), 0) * 1.12
            tg.append({"target_month": str(per), "sales_area": a, "category": cat, "sales_target_idr": round(base, -5)})
targets = pd.DataFrame(tg)

# =============================================================== INJEKSI MASALAH KUALITAS DATA
def mixed_dates(s: pd.Series) -> pd.Series:
    BLN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    r = rng.random(len(s))
    iso = s.dt.strftime("%Y-%m-%d")
    dmy = s.dt.strftime("%d/%m/%Y")
    txt = s.dt.day.astype(str).str.zfill(2) + " " + s.dt.month.map(lambda m: BLN[m - 1]) + " " + s.dt.year.astype(str)
    return pd.Series(np.where(r < 0.70, iso, np.where(r < 0.90, dmy, txt)), index=s.index)

raw = orders.copy()
raw["order_date"] = mixed_dates(raw.order_date)
raw["unit_price"] = raw.unit_price.astype(object)
idx = raw.sample(frac=0.015, random_state=1).index
raw.loc[idx, "unit_price"] = raw.loc[idx, "unit_price"].map(lambda v: f"Rp {int(v):,}".replace(",", "."))
idx = raw.sample(frac=0.02, random_state=2).index
raw.loc[idx, "discount_pct"] = (raw.loc[idx, "discount_pct"] * 100).round(1)          # 0.12 -> 12
idx = raw.sample(n=60, random_state=3).index
raw.loc[idx, "discount_pct"] = rng.choice([0.85, 0.95, 1.5, 250.0], 60)               # nilai tidak masuk akal
idx = raw.sample(frac=0.003, random_state=4).index
raw.loc[idx, "quantity"] = -raw.loc[idx, "quantity"]                                   # qty negatif
idx = raw.sample(frac=0.006, random_state=5).index
raw.loc[idx, "customer_id"] = None                                                     # customer kosong
idx = raw.sample(frac=0.01, random_state=6).index
raw.loc[idx, "product_id"] = raw.loc[idx, "product_id"].map(lambda v: rng.choice([v.lower(), f" {v} "]))
idx = raw.sample(n=40, random_state=7).index
raw.loc[idx, "product_id"] = "P999"                                                    # produk tak terdaftar
dups = raw.sample(frac=0.012, random_state=8)
raw = pd.concat([raw, dups]).sample(frac=1, random_state=9).reset_index(drop=True)     # duplikat + acak urutan

p_raw = products.drop(columns="_w").copy()
VAR = {"Personal Care": ["personal care", "Personal-Care"], "Beverage": ["Beverages", "beverage"],
       "Home Care": ["Home care", "HomeCare"], "Food": ["FOOD", "Foods"], "Baby Care": ["Baby care", "Bayi"]}
idx = p_raw.sample(n=14, random_state=10).index
p_raw.loc[idx, "category"] = p_raw.loc[idx, "category"].map(lambda c: rng.choice(VAR[c]))
idx = p_raw.sample(n=8, random_state=11).index
p_raw.loc[idx, "product_name"] = p_raw.loc[idx, "product_name"] + "  "
p_raw = pd.concat([p_raw, p_raw.sample(n=2, random_state=12)])

c_raw = customers.copy()
TYPE_VAR = {"General Trade": ["GT", "general trade"], "Modern Trade": ["MT", "modern trade"],
            "E-commerce": ["Ecommerce", "E-Commerce"], "HoReCa": ["Horeca", "HORECA"]}
idx = c_raw.sample(frac=0.06, random_state=13).index
c_raw.loc[idx, "customer_type"] = c_raw.loc[idx, "customer_type"].map(lambda t: rng.choice(TYPE_VAR[t]))
idx = c_raw.sample(frac=0.02, random_state=14).index
c_raw.loc[idx, "region_id"] = c_raw.loc[idx, "region_id"].str.lower()
idx = c_raw.sample(frac=0.01, random_state=15).index
c_raw.loc[idx, "join_date"] = None
d = c_raw.sample(n=45, random_state=16).copy()
d["customer_name"] = d.customer_name.str.upper()
c_raw = pd.concat([c_raw, d]).sample(frac=1, random_state=17)

i_raw = inventory.copy()
idx = i_raw.sample(n=95, random_state=18).index
i_raw.loc[idx, "closing_qty"] = -rng.integers(1, 50, 95)                               # error sinkronisasi
i_raw = pd.concat([i_raw, i_raw.sample(n=120, random_state=19)]).sample(frac=1, random_state=20)

m_raw = marketing.copy()
m_raw["spend_date"] = mixed_dates(m_raw.spend_date)
m_raw = pd.concat([m_raw, m_raw.sample(frac=0.01, random_state=21)])

t_raw = targets.copy()
t_raw["sales_target_idr"] = t_raw.sales_target_idr.astype(object)
idx = t_raw.sample(n=30, random_state=22).index
t_raw.loc[idx, "sales_target_idr"] = t_raw.loc[idx, "sales_target_idr"].map(lambda v: f"{int(v):,}")

cm = campaign_master.copy()
cm["start_date"] = cm.start_date.dt.strftime("%Y-%m-%d")
cm["end_date"] = cm.end_date.dt.strftime("%Y-%m-%d")

# ---------------------------------------------------------------- simpan
out = {"raw_orders.csv": raw, "raw_products.csv": p_raw, "raw_product_cost_history.csv": cost_hist,
       "raw_customers.csv": c_raw, "raw_regions.csv": regions, "raw_campaigns.csv": cm,
       "raw_marketing_spend.csv": m_raw, "raw_inventory.csv": i_raw, "raw_sales_targets.csv": t_raw}
for fn, df in out.items():
    df.to_csv(RAW / fn, index=False)
    print(f"{fn:32s} {len(df):>7,} baris")
