"""Ekspor warehouse SQLite + output analisis ke CSV siap Power BI.

Jalankan dari root repo setelah `run_pipeline.sh`:
    python powerbi/prepare_powerbi_data.py

Hasil: powerbi/data/*.csv, dibaca oleh semantic model di
`powerbi/NCG Dashboard.SemanticModel` (parameter Power Query `DataFolder`).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ncg_warehouse.db"
OUT_DIR = ROOT / "outputs"
REPORTS = ROOT / "reports"
DEST = Path(__file__).resolve().parent / "data"

GP_BRIDGE_ORDER = [
    ("volume_mix", "Volume & mix"),
    ("price", "Efek harga"),
    ("discount", "Efek diskon"),
    ("cost", "Efek biaya"),
]


def discount_band(pct: float) -> str:
    if pct < 0.05:
        return "1. <5%"
    if pct < 0.10:
        return "2. 5-10%"
    if pct < 0.15:
        return "3. 10-15%"
    if pct < 0.20:
        return "4. 15-20%"
    return "5. >=20%"


def write(df: pd.DataFrame, name: str) -> None:
    path = DEST / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"  {name:<28} {len(df):>7,} baris")


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"Warehouse tidak ditemukan: {DB}. Jalankan run_pipeline.sh dulu.")
    DEST.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    q = lambda sql: pd.read_sql(sql, con)  # noqa: E731

    print("Ekspor tabel warehouse:")

    sales = q("SELECT * FROM fct_sales")
    sales["discount_band"] = sales["discount_pct"].map(discount_band)
    sales["is_loss_line"] = (sales["gross_profit"] < 0).astype(int)
    write(sales, "fct_sales")

    write(q("SELECT * FROM fct_marketing_spend"), "fct_marketing_spend")
    write(q("SELECT * FROM fct_inventory_monthly"), "fct_inventory_monthly")
    write(q("SELECT * FROM fct_sales_target"), "fct_sales_target")

    dates = q("SELECT * FROM dim_date")
    d = pd.to_datetime(dates["date_key"])
    dates["month_start"] = d.dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
    dates["month_name"] = d.dt.strftime("%b")
    write(dates, "dim_date")

    write(q("SELECT * FROM dim_product"), "dim_product")
    write(q("SELECT * FROM dim_region"), "dim_region")
    write(q("SELECT * FROM dim_campaign"), "dim_campaign")

    customers = q("SELECT * FROM dim_customer")
    rfm = pd.read_csv(OUT_DIR / "c_customer_rfm.csv")[
        ["customer_id", "segment", "recency_days", "frequency", "monetary", "R", "F", "M"]
    ].rename(columns={"segment": "rfm_segment", "monetary": "revenue_last_12m"})
    customers = customers.merge(rfm, on="customer_id", how="left")
    customers["rfm_segment"] = customers["rfm_segment"].fillna("Tanpa transaksi")
    write(customers, "dim_customer")

    print("Ekspor hasil analisis:")

    # GP bridge: baris awal = GP 2024 per kategori, lalu 4 faktor. Visual waterfall
    # menjumlahkan semuanya, sehingga total otomatis = GP 2025.
    bridge = pd.read_csv(OUT_DIR / "a_gross_profit_bridge_by_category.csv")
    gp24 = q(
        """SELECT p.category, SUM(s.gross_profit) AS gp
           FROM fct_sales s JOIN dim_product p USING (product_id)
           WHERE s.date_key < '2025-01-01' GROUP BY 1"""
    ).set_index("category")["gp"]
    rows = []
    for _, r in bridge.iterrows():
        rows.append((1, "GP 2024", r["category"], float(gp24[r["category"]])))
        for i, (col, label) in enumerate(GP_BRIDGE_ORDER, start=2):
            rows.append((i, label, r["category"], float(r[col])))
    write(pd.DataFrame(rows, columns=["step_order", "step", "category", "value"]), "gp_bridge")

    fc = pd.read_csv(OUT_DIR / "d_forecast_monthly.csv")
    fc["month_start"] = fc["year_month"] + "-01"
    write(fc, "forecast_monthly")

    write(pd.read_csv(OUT_DIR / "d_forecast_backtest.csv"), "forecast_backtest")

    inv = pd.read_csv(OUT_DIR / "q09_inventory_health.csv")
    watch = pd.read_csv(OUT_DIR / "dashboard" / "inventory_watchlist.csv")[["product_id", "issue"]]
    inv = inv.merge(watch, on="product_id", how="left")
    inv["issue"] = inv["issue"].fillna(
        inv["days_of_inventory"].gt(180).map({True: "Overstock", False: "Normal"})
    )
    write(inv, "inventory_health")

    write(pd.read_csv(OUT_DIR / "b_campaign_incrementality_by_channel.csv"), "marketing_incrementality")
    write(pd.read_csv(OUT_DIR / "c_rfm_segments.csv"), "rfm_segments")
    write(pd.read_csv(REPORTS / "data_test_results.csv"), "data_tests")
    write(pd.read_csv(REPORTS / "data_quality_log.csv"), "data_quality_log")
    write(pd.read_csv(OUT_DIR / "e_quarantine_summary.csv"), "quarantine_summary")

    con.close()
    print(f"Selesai -> {DEST}")


if __name__ == "__main__":
    main()
