"""
01_clean_and_load.py
--------------------
Tahap EXTRACT + CLEAN + LOAD:
  1. membaca 9 file mentah di data/raw/
  2. mendeteksi & memperbaiki masalah kualitas data (semua dicatat ke reports/data_quality_log.csv)
  3. baris yang tidak bisa diperbaiki dipindah ke tabel karantina (quarantine_orders), bukan dihapus diam-diam
  4. memuat hasil bersih sebagai tabel staging (stg_*) ke warehouse SQLite: warehouse/ncg_warehouse.db
"""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, DB = ROOT / "data" / "raw", ROOT / "warehouse" / "ncg_warehouse.db"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)
DB.parent.mkdir(exist_ok=True)

log = []


def note(table, issue, n, action):
    log.append({"table": table, "issue": issue, "rows_affected": int(n), "action": action})
    print(f"  [{table}] {issue}: {n:,} -> {action}")


BULAN = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "Mei": "05", "Jun": "06",
         "Jul": "07", "Agu": "08", "Sep": "09", "Okt": "10", "Nov": "11", "Des": "12"}


def parse_mixed_date(s: pd.Series) -> pd.Series:
    """Menyeragamkan 3 format: 2024-03-05 | 05/03/2024 | 05 Mar 2024 (singkatan bulan Indonesia)."""
    s = s.astype(str).str.strip()
    iso = pd.to_datetime(s.where(s.str.match(r"^\d{4}-\d{2}-\d{2}$")), format="%Y-%m-%d", errors="coerce")
    dmy = pd.to_datetime(s.where(s.str.match(r"^\d{2}/\d{2}/\d{4}$")), format="%d/%m/%Y", errors="coerce")
    txt_norm = s.str.replace(r"^(\d{2}) (\w{3}) (\d{4})$",
                             lambda m: f"{m.group(3)}-{BULAN.get(m.group(2), '00')}-{m.group(1)}", regex=True)
    txt = pd.to_datetime(txt_norm.where(s.str.match(r"^\d{2} \w{3} \d{4}$")), format="%Y-%m-%d", errors="coerce")
    return iso.fillna(dmy).fillna(txt)


def to_number(s: pd.Series) -> pd.Series:
    """'Rp 125.000' -> 125000 ; '1,234,500' -> 1234500 ; angka tetap angka."""
    txt = s.astype(str).str.strip()
    is_rp = txt.str.startswith("Rp")
    cleaned = np.where(is_rp, txt.str.replace(r"[Rp\s\.]", "", regex=True), txt.str.replace(",", "", regex=False))
    return pd.to_numeric(pd.Series(cleaned, index=s.index), errors="coerce")


print("== PRODUCTS")
p = pd.read_csv(RAW / "raw_products.csv")
n = p.product_name.ne(p.product_name.str.strip()).sum()
p["product_name"] = p.product_name.str.strip()
note("products", "spasi berlebih di product_name", n, "trim")
CAT_MAP = {"personal care": "Personal Care", "personal-care": "Personal Care", "beverages": "Beverage",
           "beverage": "Beverage", "home care": "Home Care", "homecare": "Home Care", "food": "Food",
           "foods": "Food", "baby care": "Baby Care", "bayi": "Baby Care"}
fixed = p.category.str.lower().map(CAT_MAP).fillna(p.category)
note("products", "ejaan kategori tidak konsisten", (fixed != p.category).sum(), "standarisasi ke 5 kategori baku")
p["category"] = fixed
d = p.duplicated("product_id").sum()
p = p.drop_duplicates("product_id")
note("products", "product_id duplikat", d, "hapus duplikat")

print("== CUSTOMERS")
c = pd.read_csv(RAW / "raw_customers.csv")
c["_upper"] = c.customer_name.str.isupper()
d = c.duplicated("customer_id").sum()
c = c.sort_values(["customer_id", "_upper"]).drop_duplicates("customer_id").drop(columns="_upper")
note("customers", "customer_id duplikat (nama beda huruf besar/kecil)", d, "simpan versi nama asli")
TYPE_MAP = {"gt": "General Trade", "general trade": "General Trade", "mt": "Modern Trade",
            "modern trade": "Modern Trade", "ecommerce": "E-commerce", "e-commerce": "E-commerce",
            "horeca": "HoReCa"}
fixed = c.customer_type.str.lower().map(TYPE_MAP)
note("customers", "kode customer_type tidak baku (GT/MT/...)", (fixed != c.customer_type).sum(), "mapping ke 4 tipe baku")
c["customer_type"] = fixed
n = c.region_id.str.islower().sum()
c["region_id"] = c.region_id.str.upper()
note("customers", "region_id huruf kecil", n, "upper-case")

print("== ORDERS")
o = pd.read_csv(RAW / "raw_orders.csv", dtype={"customer_id": str, "product_id": str, "campaign_id": str})
start_rows = len(o)
d = o.duplicated().sum()
o = o.drop_duplicates()
note("orders", "baris transaksi duplikat persis", d, "hapus duplikat")
o["order_date_raw"] = o.order_date
o["order_date"] = parse_mixed_date(o.order_date)
fmt_nonstd = (~o.order_date_raw.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")).sum()
note("orders", "format tanggal tidak standar (DD/MM/YYYY, '05 Mar 2024')", fmt_nonstd, "parse ke ISO date")
n = (~o.product_id.str.match(r"^P[A-Z]\d{2}$|^P999$")).sum()
o["product_id"] = o.product_id.str.strip().str.upper()
note("orders", "product_id huruf kecil/berspasi", n, "trim + upper-case")
n = o.unit_price.astype(str).str.startswith("Rp").sum()
o["unit_price"] = to_number(o.unit_price)
note("orders", "unit_price berupa teks 'Rp 125.000'", n, "konversi ke angka")
o["discount_pct"] = pd.to_numeric(o.discount_pct)
m = (o.discount_pct > 1) & (o.discount_pct <= 60)
note("orders", "diskon tersimpan sebagai persen utuh (12 = 12%)", m.sum(), "dibagi 100")
o.loc[m, "discount_pct"] = o.loc[m, "discount_pct"] / 100

# isi customer_id kosong dari baris lain dalam order yang sama
miss = o.customer_id.isna()
sibling = o[~miss].groupby("order_id").customer_id.first()
o.loc[miss, "customer_id"] = o.loc[miss, "order_id"].map(sibling)
recovered = miss.sum() - o.customer_id.isna().sum()
note("orders", "customer_id kosong - dipulihkan dari baris lain di order yang sama", recovered, "isi dari order_id")

valid_products = set(p.product_id)
reasons = pd.Series("", index=o.index)
reasons[o.customer_id.isna()] += "customer_id kosong & tak bisa dipulihkan; "
reasons[o.quantity <= 0] += "quantity <= 0; "
reasons[(o.discount_pct < 0) | (o.discount_pct > 0.6)] += "diskon di luar batas 0-60%; "
reasons[~o.product_id.isin(valid_products)] += "product_id tidak ada di master; "
reasons[o.order_date.isna()] += "tanggal tidak terbaca; "
reasons[o.unit_price.isna()] += "harga tidak terbaca; "
bad = reasons != ""
for r in ["customer_id kosong", "quantity <= 0", "diskon di luar batas", "product_id tidak ada", "tanggal", "harga"]:
    k = reasons.str.contains(r).sum()
    if k:
        note("orders", f"tidak valid: {r}", k, "karantina")
quarantine = o[bad].assign(reject_reason=reasons[bad].str.rstrip("; "))
o = o[~bad].drop(columns="order_date_raw")
d = o.duplicated(["order_id", "line_no"]).sum()
o = o.drop_duplicates(["order_id", "line_no"])
note("orders", "duplikat (order_id, line_no) setelah normalisasi", d, "hapus duplikat")
o["order_date"] = o.order_date.dt.strftime("%Y-%m-%d")
print(f"  orders: {start_rows:,} baris mentah -> {len(o):,} bersih, {len(quarantine):,} dikarantina")

# join_date kosong -> isi dengan tanggal order pertama
first_order = o.groupby("customer_id").order_date.min()
m = c.join_date.isna()
c.loc[m, "join_date"] = c.loc[m, "customer_id"].map(first_order)
note("customers", "join_date kosong", m.sum(), "isi dengan tanggal order pertama")

print("== INVENTORY")
inv = pd.read_csv(RAW / "raw_inventory.csv")
d = inv.duplicated().sum()
inv = inv.drop_duplicates()
note("inventory", "snapshot duplikat", d, "hapus duplikat")
expected = inv.opening_qty + inv.received_qty - inv.shipped_qty
m = inv.closing_qty != expected
note("inventory", "closing_qty negatif / tidak sama dengan opening+received-shipped", m.sum(),
     "hitung ulang closing_qty")
inv.loc[m, "closing_qty"] = expected[m]

print("== MARKETING")
mk = pd.read_csv(RAW / "raw_marketing_spend.csv")
d = mk.duplicated().sum()
mk = mk.drop_duplicates()
note("marketing_spend", "baris biaya harian duplikat", d, "hapus duplikat")
n = (~mk.spend_date.str.match(r"^\d{4}-\d{2}-\d{2}$")).sum()
mk["spend_date"] = parse_mixed_date(mk.spend_date).dt.strftime("%Y-%m-%d")
note("marketing_spend", "format tanggal tidak standar", n, "parse ke ISO date")

print("== TARGETS")
t = pd.read_csv(RAW / "raw_sales_targets.csv", dtype={"sales_target_idr": str})
n = t.sales_target_idr.str.contains(",").sum()
t["sales_target_idr"] = to_number(t.sales_target_idr)
note("sales_targets", "angka target berformat teks '1,234,000'", n, "konversi ke angka")

regions = pd.read_csv(RAW / "raw_regions.csv")
camps = pd.read_csv(RAW / "raw_campaigns.csv")
cost = pd.read_csv(RAW / "raw_product_cost_history.csv")

# ---------------------------------------------------------------- load
DB.unlink(missing_ok=True)
with sqlite3.connect(DB) as con:
    for name, df in {"stg_products": p, "stg_customers": c, "stg_regions": regions, "stg_orders": o,
                     "stg_product_cost_history": cost, "stg_campaigns": camps, "stg_marketing_spend": mk,
                     "stg_inventory": inv, "stg_sales_targets": t, "quarantine_orders": quarantine}.items():
        df.to_sql(name, con, index=False)
        print(f"  loaded {name:28s} {len(df):>7,}")

pd.DataFrame(log).to_csv(REPORTS / "data_quality_log.csv", index=False)
print(f"\nData quality log: {len(log)} temuan -> reports/data_quality_log.csv")
