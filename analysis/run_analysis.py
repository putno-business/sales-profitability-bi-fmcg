"""
run_analysis.py
---------------
Tahap ANALYSIS: menjawab pertanyaan bisnis manajemen PT Nusantara Consumer Goods (data simulasi).
  - menjalankan analysis/sql/q*.sql -> outputs/q*.csv
  - analisis lanjutan di Python:
      A. Gross profit bridge 2024 -> 2025 (volume, harga, diskon, biaya)
      B. Inkrementalitas kampanye (pre-period vs campaign period)
      C. Segmentasi pelanggan RFM
      D. Forecast penjualan (backtest 3 metode, lalu proyeksi Q1-2026)
      E. Rekonsiliasi gudang vs penjualan
  - grafik -> outputs/charts/*.png ; ringkasan angka -> outputs/summary.json
"""
from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ncg_warehouse.db"
OUT, CH = ROOT / "outputs", ROOT / "outputs" / "charts"
CH.mkdir(parents=True, exist_ok=True)
con = sqlite3.connect(DB)
sql = lambda s: pd.read_sql(s, con)

# ------------------------------------------------------------------ SQL business questions
res = {}
for f in sorted((ROOT / "analysis" / "sql").glob("q*.sql")):
    df = sql(f.read_text())
    df.to_csv(OUT / f"{f.stem}.csv", index=False)
    res[f.stem] = df
    print(f"  {f.stem:34s} {len(df):>4} rows")

summary = {}
k = res["q01_kpi_yearly"].set_index("year")
summary["kpi"] = k.to_dict(orient="index")
summary["kpi"]["growth"] = {
    "net_revenue": round(k.loc["2025", "net_revenue"] / k.loc["2024", "net_revenue"] - 1, 4),
    "gross_profit": round(k.loc["2025", "gross_profit"] / k.loc["2024", "gross_profit"] - 1, 4)}

# ------------------------------------------------------------------ A. Gross profit bridge
s = sql("""SELECT product_id, substr(date_key,1,4) yr, SUM(quantity) q, SUM(gross_revenue) gross,
                  SUM(discount_amount) disc, SUM(cogs) cogs, SUM(gross_profit) gp
           FROM fct_sales GROUP BY 1,2""")
w = s.pivot(index="product_id", columns="yr").fillna(0)
Q24, Q25 = w["q"]["2024"], w["q"]["2025"]
P24, P25 = (w["gross"]["2024"] / Q24).fillna(0), (w["gross"]["2025"] / Q25).fillna(0)
D24, D25 = (w["disc"]["2024"] / w["gross"]["2024"]).fillna(0), (w["disc"]["2025"] / w["gross"]["2025"]).fillna(0)
C24, C25 = (w["cogs"]["2024"] / Q24).fillna(0), (w["cogs"]["2025"] / Q25).fillna(0)
unit_gp24 = P24 * (1 - D24) - C24
bridge = pd.DataFrame({
    "volume_mix": (Q25 - Q24) * unit_gp24,
    "price": Q25 * (P25 - P24) * (1 - D24),
    "discount": Q25 * P25 * (D24 - D25),
    "cost": -Q25 * (C25 - C24)})
gp24, gp25 = w["gp"]["2024"].sum(), w["gp"]["2025"].sum()
b = bridge.sum()
assert abs(gp24 + b.sum() - gp25) < 1000, "bridge tidak balance"
cat = sql("SELECT product_id, category FROM dim_product").set_index("product_id").category
bridge_cat = bridge.groupby(cat).sum().round()
bridge_cat.to_csv(OUT / "a_gross_profit_bridge_by_category.csv")
summary["gp_bridge"] = {"gp_2024": round(gp24), **{k2: round(v) for k2, v in b.items()}, "gp_2025": round(gp25)}
summary["gp_bridge_by_category"] = bridge_cat.to_dict(orient="index")
print("  A. GP bridge:", {k2: f"{v/1e9:.2f} M" for k2, v in summary["gp_bridge"].items()})

# ------------------------------------------------------------------ B. Campaign incrementality
TARGET_CHANNELS = {"Meta Ads": ["E-commerce"], "Google Ads": ["E-commerce"], "TikTok Ads": ["E-commerce"],
                   "Trade Promo": ["General Trade", "Modern Trade"], "In-store Display": ["Modern Trade"]}
daily = sql("""SELECT s.date_key, s.sales_channel, p.category, SUM(s.net_revenue) rev, SUM(s.gross_profit) gp
               FROM fct_sales s JOIN dim_product p USING(product_id) GROUP BY 1,2,3""")
daily["date_key"] = pd.to_datetime(daily.date_key)
camp = res["q08_marketing_channel_roi"]
cp = sql("SELECT * FROM mart_campaign_performance")
rows = []
# Difference-in-differences: grup treatment = channel & kategori yang ditarget kampanye,
# grup kontrol = kategori yang sama di channel yang TIDAK ditarget. Kontrol menyerap efek musiman/tren.
for _, c in cp.iterrows():
    st, en = pd.Timestamp(c.start_date), pd.Timestamp(c.end_date)
    n = (en - st).days + 1
    if st - pd.Timedelta(days=n) < pd.Timestamp("2024-01-01"):
        continue  # tidak ada pre-period lengkap
    base = daily if c.target_category == "All" else daily[daily.category == c.target_category]
    is_t = base.sales_channel.isin(TARGET_CHANNELS[c.marketing_channel])
    in_during = (base.date_key >= st) & (base.date_key <= en)
    in_pre = (base.date_key >= st - pd.Timedelta(days=n)) & (base.date_key < st)
    t_pre, t_dur = base[is_t & in_pre], base[is_t & in_during]
    c_pre, c_dur = base[~is_t & in_pre], base[~is_t & in_during]
    ratio_rev = c_dur.rev.sum() / c_pre.rev.sum()
    ratio_gp = c_dur.gp.sum() / c_pre.gp.sum()
    inc_rev = t_dur.rev.sum() - t_pre.rev.sum() * ratio_rev
    inc_gp = t_dur.gp.sum() - t_pre.gp.sum() * ratio_gp
    rows.append({"campaign_id": c.campaign_id, "marketing_channel": c.marketing_channel,
                 "target_category": c.target_category, "spend": c.spend_idr,
                 "treatment_revenue": t_dur.rev.sum(), "expected_revenue_without_campaign": t_pre.rev.sum() * ratio_rev,
                 "incremental_revenue": inc_rev, "incremental_gp": inc_gp,
                 "incremental_profit_after_spend": inc_gp - c.spend_idr})
inc = pd.DataFrame(rows)
inc.to_csv(OUT / "b_campaign_incrementality.csv", index=False)
inc_ch = inc.groupby("marketing_channel").agg(campaigns=("campaign_id", "count"), spend=("spend", "sum"),
                                              incremental_revenue=("incremental_revenue", "sum"),
                                              incremental_gp=("incremental_gp", "sum")).reset_index()
inc_ch["incremental_roas"] = (inc_ch.incremental_revenue / inc_ch.spend).round(2)
inc_ch["incremental_profit_roi"] = ((inc_ch.incremental_gp - inc_ch.spend) / inc_ch.spend).round(2)
inc_ch.to_csv(OUT / "b_campaign_incrementality_by_channel.csv", index=False)
summary["marketing"] = res["q08_marketing_channel_roi"].merge(
    inc_ch[["marketing_channel", "incremental_roas", "incremental_profit_roi"]], on="marketing_channel").to_dict(orient="records")
print("  B. incrementality:\n", inc_ch.to_string())

# ------------------------------------------------------------------ C. RFM segmentation
snap = pd.Timestamp("2025-12-31")
o = sql("SELECT customer_id, order_id, date_key, net_revenue FROM fct_sales")
o["date_key"] = pd.to_datetime(o.date_key)
last12 = o[o.date_key > snap - pd.Timedelta(days=365)]
rfm = o.groupby("customer_id").agg(last_order=("date_key", "max"), first_order=("date_key", "min"))
rfm["recency_days"] = (snap - rfm.last_order).dt.days
rfm["frequency"] = last12.groupby("customer_id").order_id.nunique().reindex(rfm.index).fillna(0)
rfm["monetary"] = last12.groupby("customer_id").net_revenue.sum().reindex(rfm.index).fillna(0)
rfm["R"] = pd.qcut(rfm.recency_days.rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["F"] = pd.qcut(rfm.frequency.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["M"] = pd.qcut(rfm.monetary.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segment(r):
    if (snap - r.first_order).days <= 90:
        return "New Customers"
    if r.R >= 4 and r.F >= 4:
        return "Champions"
    if r.R >= 3 and r.F >= 3:
        return "Loyal Customers"
    if r.R >= 4 and r.F <= 2:
        return "Potential Loyalists"
    if r.R <= 2 and r.F >= 3:
        return "At Risk"
    if r.R <= 2:
        return "Hibernating / Lost"
    return "Need Attention"


rfm["segment"] = rfm.apply(segment, axis=1)
rev_hist = o.groupby("customer_id").net_revenue.sum()
rfm["lifetime_revenue"] = rev_hist
rfm.reset_index().to_csv(OUT / "c_customer_rfm.csv", index=False)
seg = rfm.groupby("segment").agg(customers=("R", "size"), revenue_last_12m=("monetary", "sum"),
                                 lifetime_revenue=("lifetime_revenue", "sum"),
                                 avg_recency_days=("recency_days", "mean")).round(0)
seg["share_customers"] = (seg.customers / seg.customers.sum()).round(4)
seg["share_revenue_12m"] = (seg.revenue_last_12m / seg.revenue_last_12m.sum()).round(4)
seg = seg.sort_values("revenue_last_12m", ascending=False)
seg.to_csv(OUT / "c_rfm_segments.csv")
summary["rfm"] = seg.reset_index().to_dict(orient="records")
print("  C. RFM:\n", seg.to_string())

# ------------------------------------------------------------------ D. Forecast
mt = res["q02_monthly_trend"].set_index("year_month").net_revenue
train, test = mt[:"2025-09"], mt["2025-10":]


def f_ma3(hist, months):
    return pd.Series([hist.iloc[-3:].mean()] * len(months), index=months)


def f_snaive(hist, months):
    return pd.Series([hist[f"{int(m[:4]) - 1}{m[4:]}"] for m in months], index=months)


def f_snaive_growth(hist, months):
    last9 = hist.iloc[-9:]
    prev9 = hist[[f"{int(m[:4]) - 1}{m[4:]}" for m in last9.index]]
    g = last9.sum() / prev9.sum()
    return f_snaive(hist, months) * g


methods = {"Moving Average 3 bulan": f_ma3, "Seasonal Naive": f_snaive, "Seasonal Naive x Growth": f_snaive_growth}
bt = []
for name, fn in methods.items():
    pred = fn(train, list(test.index))
    mape = float((abs(pred - test) / test).mean())
    bt.append({"method": name, "mape": round(mape, 4), **{f"pred_{m}": round(v) for m, v in pred.items()}})
bt = pd.DataFrame(bt).sort_values("mape")
bt.to_csv(OUT / "d_forecast_backtest.csv", index=False)
best = bt.iloc[0].method
fut_months = ["2026-01", "2026-02", "2026-03"]
# untuk musim 2026: Ramadan diperkirakan mulai ~18 Feb 2026, Lebaran ~20 Mar 2026 -> pola mirip 2025 (puncak Feb-Mar)
fut = methods[best](mt, fut_months)
fc = pd.DataFrame({"year_month": list(mt.index) + fut_months,
                   "actual": list(mt.values) + [None] * 3,
                   "backtest_pred": [None] * len(train) + list(methods[best](train, list(test.index)).round()) + [None] * 3,
                   "forecast": [None] * len(mt) + list(fut.round())})
fc.to_csv(OUT / "d_forecast_monthly.csv", index=False)
summary["forecast"] = {"best_method": best, "backtest": bt.to_dict(orient="records"),
                       "forecast_q1_2026": {m: round(v) for m, v in fut.items()},
                       "forecast_q1_2026_total": round(fut.sum()),
                       "actual_q1_2025_total": round(mt[["2025-01", "2025-02", "2025-03"]].sum())}
print("  D. Forecast backtest:\n", bt[["method", "mape"]].to_string())

# ------------------------------------------------------------------ E. Reconciliation
rec = sql(open(ROOT / "tests" / "singular" / "assert_inventory_shipped_matches_sales.sql").read().split("\n", 1)[1])
quar = sql("SELECT reject_reason, COUNT(*) n, SUM(ABS(quantity)) units FROM quarantine_orders GROUP BY 1")
quar.to_csv(OUT / "e_quarantine_summary.csv", index=False)
summary["reconciliation"] = {"cells_with_gap": len(rec), "units_gap": int((rec.shipped_qty - rec.sold_qty).sum()),
                             "quarantined_lines": int(quar.n.sum()), "quarantined_units": int(quar.units.sum())}
dq = pd.read_csv(ROOT / "reports" / "data_quality_log.csv")
tr = pd.read_csv(ROOT / "reports" / "data_test_results.csv")
summary["data_quality"] = {"issues_logged": len(dq), "rows_fixed_or_flagged": int(dq.rows_affected.sum()),
                           "tests_total": len(tr), "tests_pass": int((tr.status == "PASS").sum()),
                           "tests_warn": int((tr.status == "WARN").sum()), "tests_fail": int((tr.status == "FAIL").sum())}

# ------------------------------------------------------------------ highlights from SQL outputs
c3 = res["q03_category_profitability"]
summary["category"] = c3.to_dict(orient="records")
summary["area"] = res["q06_area_growth_target"].to_dict(orient="records")
summary["discount_bands"] = res["q05_discount_bands"].to_dict(orient="records")
p4 = res["q04_product_revenue_vs_margin"]
summary["top_products"] = p4.head(10).to_dict(orient="records")
inv9 = res["q09_inventory_health"]
summary["inventory"] = {
    "slow_movers": inv9[inv9.days_of_inventory > 180][["product_id", "product_name", "days_of_inventory", "stock_value_dec2025"]].to_dict(orient="records"),
    "slow_mover_stock_value": float(inv9[inv9.days_of_inventory > 180].stock_value_dec2025.sum()),
    "stockout_risk": inv9.sort_values("low_cover_area_months", ascending=False).head(5)[["product_id", "product_name", "low_cover_area_months", "days_of_inventory"]].to_dict(orient="records")}
summary["concentration"] = res["q10_customer_concentration"].iloc[0].to_dict()
summary["channel"] = res["q07_channel_performance"].to_dict(orient="records")
(OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=float))

# ------------------------------------------------------------------ charts (palet tervalidasi, 1 sumbu, label langsung)
S1, S2, S3, S8 = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK2,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.titleweight": "bold",
                     "axes.titlesize": 12, "axes.titlecolor": INK, "axes.titlelocation": "left"})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(CH / name, dpi=150)
    plt.close(fig)


m2 = res["q02_monthly_trend"]
fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(m2.year_month, m2.net_revenue / 1e9, color=S1, lw=2, marker="o", ms=4, label="Net revenue")
ax.plot(m2.year_month, m2.gross_profit / 1e9, color=S2, lw=2, marker="o", ms=4, label="Gross profit")
ax.set_ylabel("Rp miliar")
ax.set_title("Revenue naik lebih cepat daripada gross profit")
ax.text(len(m2) - 1, m2.net_revenue.iloc[-1] / 1e9 + .3, "Net revenue", color=INK2, ha="right")
ax.text(len(m2) - 1, m2.gross_profit.iloc[-1] / 1e9 + .3, "Gross profit", color=INK2, ha="right")
ax.legend(frameon=False, loc="upper left")
plt.xticks(rotation=60, fontsize=8)
save(fig, "01_monthly_revenue_profit.png")

fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(c3))
ax.bar(x - .2, c3.gm_2024 * 100, .38, color=S1, label="2024")
ax.bar(x + .2, c3.gm_2025 * 100, .38, color=S2, label="2025")
for i, r in c3.iterrows():
    ax.text(i + .2, r.gm_2025 * 100 + .6, f"{r.gm_2025:.1%}", ha="center", fontsize=8, color=INK2)
ax.set_xticks(x, c3.category)
ax.set_ylabel("Gross margin (%)")
ax.set_title("Gross margin per kategori: Beverage tergerus paling dalam")
ax.legend(frameon=False)
save(fig, "02_category_margin.png")

bb = summary["gp_bridge"]
labels = ["GP 2024", "Volume & mix", "Harga", "Diskon", "Biaya (COGS)", "GP 2025"]
vals = [bb["gp_2024"], bb["volume_mix"], bb["price"], bb["discount"], bb["cost"], bb["gp_2025"]]
fig, ax = plt.subplots(figsize=(9, 4))
cum = 0
for i, (lab, v) in enumerate(zip(labels, vals)):
    if i in (0, len(vals) - 1):
        ax.bar(i, v / 1e9, color="#898781", width=.6)
        cum = v if i == 0 else cum
        ax.text(i, v / 1e9 + .2, f"{v/1e9:.2f}", ha="center", fontsize=9, color=INK)
    else:
        ax.bar(i, v / 1e9, bottom=cum / 1e9, color=S3 if v >= 0 else S8, width=.6)
        ax.text(i, (cum + max(v, 0)) / 1e9 + .2, f"{v/1e9:+.2f}", ha="center", fontsize=9, color=INK)
        cum += v
ax.set_xticks(range(len(labels)), labels)
ax.set_ylim(0, (bb["gp_2024"] + max(0, bb["volume_mix"]) + max(0, bb["price"]) + max(0, bb["discount"])) / 1e9 * 1.12)
ax.set_ylabel("Rp miliar")
ax.set_title("Gross profit bridge 2024 ke 2025: kenaikan biaya memakan hasil pertumbuhan volume")
save(fig, "03_gross_profit_bridge.png")

d5 = res["q05_discount_bands"]
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(d5.discount_band.str[3:], d5.gross_margin * 100, color=S1, width=.6)
for i, r in d5.iterrows():
    ax.text(i, r.gross_margin * 100 + .4, f"{r.gross_margin:.1%}", ha="center", fontsize=9, color=INK2)
ax.set_xlabel("Tingkat diskon per order line")
ax.set_ylabel("Gross margin (%)")
ax.set_title("Semakin besar diskon, semakin tipis margin")
save(fig, "04_discount_vs_margin.png")

mk = pd.DataFrame(summary["marketing"]).sort_values("profit_roi")
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(mk.marketing_channel, mk.profit_roi * 100, color=[S3 if v >= 0 else S8 for v in mk.profit_roi], height=.55)
for i, (v, r) in enumerate(zip(mk.profit_roi, mk.roas)):
    ax.text(v * 100 + (3 if v >= 0 else -3), i, f"{v:+.0%}  (ROAS {r:.1f}x)", va="center",
            ha="left" if v >= 0 else "right", fontsize=9, color=INK2)
ax.axvline(0, color="#c3c2b7", lw=1)
ax.set_xlabel("Profit ROI = (gross profit teratribusi - biaya) / biaya (%)")
ax.set_title("ROAS tinggi belum tentu untung: profit ROI per channel marketing")
ax.set_xlim(min(mk.profit_roi.min() * 100 * 1.9, -10), max(mk.profit_roi.max() * 100 * 1.6, 15))
save(fig, "05_marketing_profit_roi.png")

a6 = res["q06_area_growth_target"].sort_values("yoy_growth")
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(a6.sales_area, a6.achievement_2025 * 100, color=S1, height=.55)
ax.axvline(100, color=S8, lw=1, ls="--")
for i, r in enumerate(a6.itertuples()):
    ax.text(r.achievement_2025 * 100 + 1, i, f"{r.achievement_2025:.0%}  | YoY {r.yoy_growth:+.0%}", va="center", fontsize=9, color=INK2)
ax.set_xlim(0, a6.achievement_2025.max() * 100 * 1.35)
ax.set_xlabel("Pencapaian target 2025 (%) - garis putus = 100%")
ax.set_title("Pencapaian target & pertumbuhan per area")
save(fig, "06_area_target_achievement.png")

sg = seg.reset_index().sort_values("revenue_last_12m")
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(sg.segment, sg.revenue_last_12m / 1e9, color=S1, height=.55)
for i, r in enumerate(sg.itertuples()):
    ax.text(r.revenue_last_12m / 1e9 + .3, i, f"{r.customers:,} pelanggan ({r.share_revenue_12m:.0%} revenue)", va="center", fontsize=9, color=INK2)
ax.set_xlim(0, sg.revenue_last_12m.max() / 1e9 * 1.6)
ax.set_xlabel("Revenue 12 bulan terakhir (Rp miliar)")
ax.set_title("Segmentasi pelanggan RFM")
save(fig, "07_rfm_segments.png")

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(fc.year_month, fc.actual / 1e9, color=S1, lw=2, marker="o", ms=4, label="Aktual")
ax.plot(fc.year_month, fc.backtest_pred / 1e9, color=S2, lw=2, ls="--", marker="o", ms=4, label=f"Backtest ({best})")
ax.plot(fc.year_month, fc.forecast / 1e9, color=S3, lw=2, marker="o", ms=5, label="Forecast Q1-2026")
ax.set_ylabel("Rp miliar")
ax.set_title(f"Forecast net revenue - MAPE backtest {bt.iloc[0].mape:.1%}")
ax.legend(frameon=False, loc="upper left")
plt.xticks(rotation=60, fontsize=8)
save(fig, "08_forecast.png")
print("  charts saved ->", CH)
