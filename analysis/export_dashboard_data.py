"""
export_dashboard_data.py
------------------------
Menyiapkan CSV ringkas untuk dashboard (outputs/dashboard/*.csv) dari hasil run_analysis.py.
Bisa juga dipakai sebagai sumber data Power BI / Looker Studio.
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
O, D = ROOT / "outputs", ROOT / "outputs" / "dashboard"
D.mkdir(exist_ok=True)
s = json.loads((O / "summary.json").read_text())

pd.read_csv(O / "q01_kpi_yearly.csv").to_csv(D / "kpi_yearly.csv", index=False)
fc = pd.read_csv(O / "d_forecast_monthly.csv").merge(
    pd.read_csv(O / "q02_monthly_trend.csv")[["year_month", "gross_profit"]], on="year_month", how="left")
fc.to_csv(D / "monthly_forecast.csv", index=False)
pd.read_csv(O / "d_forecast_backtest.csv")[["method", "mape"]].to_csv(D / "forecast_backtest.csv", index=False)
pd.read_csv(O / "q03_category_profitability.csv").to_csv(D / "category.csv", index=False)
b = s["gp_bridge"]
pd.DataFrame([{"step": "GP 2024", "value": b["gp_2024"], "kind": "total"},
              {"step": "Volume & mix", "value": b["volume_mix"], "kind": "delta"},
              {"step": "Harga", "value": b["price"], "kind": "delta"},
              {"step": "Diskon", "value": b["discount"], "kind": "delta"},
              {"step": "Biaya (COGS)", "value": b["cost"], "kind": "delta"},
              {"step": "GP 2025", "value": b["gp_2025"], "kind": "total"}]).to_csv(D / "gp_bridge.csv", index=False)
d = pd.read_csv(O / "q05_discount_bands.csv")
d["discount_band"] = d.discount_band.str[3:]
d.to_csv(D / "discount_bands.csv", index=False)
pd.read_csv(O / "q06_area_growth_target.csv").to_csv(D / "area.csv", index=False)
mk = pd.read_csv(O / "q08_marketing_channel_roi.csv").merge(
    pd.read_csv(O / "b_campaign_incrementality_by_channel.csv")[
        ["marketing_channel", "incremental_revenue", "incremental_gp", "incremental_roas", "incremental_profit_roi"]],
    on="marketing_channel")
mk["breakeven_roas"] = (mk.attributed_revenue / mk.attributed_gross_profit).round(2)
mk.drop(columns=["ctr"]).to_csv(D / "marketing.csv", index=False)
pd.read_csv(O / "c_rfm_segments.csv").to_csv(D / "rfm.csv", index=False)
pd.read_csv(O / "q04_product_revenue_vs_margin.csv").head(12).to_csv(D / "top_products.csv", index=False)
inv = pd.read_csv(O / "q09_inventory_health.csv")
risk = inv.sort_values("low_cover_area_months", ascending=False).head(5).assign(issue="Risiko stockout")
slow = inv[inv.days_of_inventory > 180].assign(issue="Overstock (>180 hari stok)")
pd.concat([risk, slow])[["product_id", "product_name", "category", "issue", "units_shipped_2025", "days_of_inventory",
                         "low_cover_area_months", "stock_value_dec2025"]].to_csv(D / "inventory_watchlist.csv", index=False)
dq = pd.read_csv(ROOT / "reports" / "data_quality_log.csv")
dq.insert(0, "no", range(1, len(dq) + 1))
dq.to_csv(D / "data_quality_log.csv", index=False)
tr = pd.read_csv(ROOT / "reports" / "data_test_results.csv")
import sqlite3
clean_lines = sqlite3.connect(ROOT / "warehouse" / "ncg_warehouse.db").execute("SELECT COUNT(*) FROM fct_sales").fetchone()[0]
raw_lines = sum(1 for _ in open(ROOT / "data" / "raw" / "raw_orders.csv")) - 1
pd.DataFrame([{"tests_total": len(tr), "tests_pass": int((tr.status == "PASS").sum()),
               "tests_warn": int((tr.status == "WARN").sum()), "tests_fail": int((tr.status == "FAIL").sum()),
               "raw_order_lines": raw_lines, "clean_order_lines": clean_lines,
               "quarantined_lines": s["reconciliation"]["quarantined_lines"], "issues_logged": len(dq)}]
             ).to_csv(D / "data_quality_summary.csv", index=False)
print("dashboard CSVs ->", D)
