"""Generate proyek Power BI (PBIP: semantic model TMDL + report PBIR) untuk NCG.

    python powerbi/prepare_powerbi_data.py   # CSV -> powerbi/data
    python powerbi/build_pbip.py             # tulis "powerbi/NCG Dashboard.pbip"

Buka "NCG Dashboard.pbip" di Power BI Desktop, lalu klik Refresh.
Semua definisi (tabel, relasi, measure DAX, halaman, visual) ada di file ini,
sehingga dashboard bisa direproduksi dan di-review lewat git.
"""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "NCG Dashboard"
SM_DIR = HERE / f"{NAME}.SemanticModel"
RPT_DIR = HERE / f"{NAME}.Report"
DATA_DIR = HERE / "data"
PBI_BIN = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin")
BASE_THEME = "Fluent2-CY26SU08"

NS = uuid.UUID("6f1c2d64-8f3e-4b8e-9a51-2c9f0f2b7a10")


def gid(*parts: str) -> str:
    """lineageTag/ID deterministik supaya diff git tetap stabil."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def short_id(*parts: str) -> str:
    return gid(*parts).replace("-", "")[:20]


# --------------------------------------------------------------------------------------
# 1. Semantic model
# --------------------------------------------------------------------------------------
# (nama kolom di model, tipe, format, summarizeBy, hidden, nama kolom di CSV)
S, I, D, T = "string", "int64", "double", "dateTime"
RP, PCT, NUM = "#,0", "0.0%", "#,0"


def c(name, typ, fmt=None, summ=None, hidden=False, src=None, sort_by=None, key=False):
    if summ is None:
        summ = "sum" if typ in (I, D) else "none"
    return dict(name=name, typ=typ, fmt=fmt, summ=summ, hidden=hidden, src=src or name,
                sort_by=sort_by, key=key)


TABLES: dict[str, dict] = {
    "fct_sales": dict(file="fct_sales", cols=[
        c("order_id", S), c("line_no", I, summ="none", hidden=True), c("order_line_key", S, hidden=True),
        c("date_key", T, hidden=True), c("customer_id", S, hidden=True), c("product_id", S, hidden=True),
        c("region_id", S, hidden=True), c("sales_area", S, hidden=True), c("sales_channel", S),
        c("campaign_id", S, hidden=True), c("quantity", I, NUM), c("unit_price", I, RP, "none"),
        c("discount_pct", D, PCT, "none"), c("gross_revenue", D, RP), c("discount_amount", D, RP),
        c("net_revenue", D, RP), c("unit_cost", I, RP, "none"), c("cogs", D, RP),
        c("gross_profit", D, RP), c("discount_band", S), c("is_loss_line", I, NUM)]),
    "fct_marketing_spend": dict(file="fct_marketing_spend", cols=[
        c("date_key", T, hidden=True), c("campaign_id", S, hidden=True), c("marketing_channel", S, hidden=True),
        c("spend_idr", D, RP), c("impressions", D, NUM), c("clicks", D, NUM)]),
    "fct_inventory_monthly": dict(file="fct_inventory_monthly", cols=[
        c("snapshot_month", T, hidden=True), c("year_month", S, hidden=True), c("warehouse_area", S),
        c("product_id", S, hidden=True), c("opening_qty", I, NUM), c("received_qty", I, NUM),
        c("shipped_qty", I, NUM), c("closing_qty", I, NUM)]),
    "fct_sales_target": dict(file="fct_sales_target", hidden=True, cols=[
        c("year_month", S), c("sales_area", S), c("category", S), c("sales_target_idr", D, RP)]),
    "dim_date": dict(file="dim_date", date_table=True, cols=[
        c("date_key", T, key=True), c("year", I, "0", "none"), c("month", I, "0", "none"),
        c("year_month", S), c("quarter", S), c("day_of_week", I, "0", "none", hidden=True),
        c("is_ramadan", I, "0", "none"), c("is_lebaran", I, "0", "none"), c("month_start", T),
        c("month_name", S, sort_by="month")]),
    "dim_product": dict(file="dim_product", cols=[
        c("product_id", S, key=True), c("product_name", S), c("category", S), c("brand", S),
        c("list_price", I, RP, "none"), c("current_unit_cost", I, RP, "none"),
        c("list_margin_pct", D, PCT, "none")]),
    "dim_region": dict(file="dim_region", cols=[
        c("region_id", S, key=True), c("city", S), c("province", S), c("sales_area", S)]),
    "dim_campaign": dict(file="dim_campaign", cols=[
        c("campaign_id", S, key=True), c("campaign_name", S), c("marketing_channel", S),
        c("target_category", S), c("start_date", T), c("end_date", T), c("duration_days", I, NUM, "none")]),
    "dim_customer": dict(file="dim_customer", cols=[
        c("customer_id", S, key=True), c("customer_name", S), c("customer_type", S),
        c("region_id", S, hidden=True), c("sales_area", S), c("join_date", T), c("first_order_date", T),
        c("last_order_date", T), c("first_order_cohort", S), c("has_orders", I, "0", "none"),
        c("rfm_segment", S), c("recency_days", D, NUM, "none"), c("frequency", D, NUM, "none"),
        c("revenue_last_12m", D, RP, "none"), c("R", D, "0", "none"), c("F", D, "0", "none"),
        c("M", D, "0", "none")]),
    "gp_bridge": dict(file="gp_bridge", cols=[
        c("step_order", I, "0", "none", hidden=True), c("step", S, sort_by="step_order"),
        c("category", S), c("value", D, RP)]),
    "forecast_monthly": dict(file="forecast_monthly", cols=[
        c("year_month", S), c("actual", D, RP), c("backtest_pred", D, RP), c("forecast", D, RP),
        c("month_start", T)]),
    "forecast_backtest": dict(file="forecast_backtest", cols=[c("method", S), c("mape", D, PCT, "none")]),
    "inventory_health": dict(file="inventory_health", cols=[
        c("product_id", S, hidden=True), c("product_name", S), c("category", S),
        c("units_shipped_2025", I, NUM, "none"), c("avg_stock_units", D, NUM, "none"),
        c("inventory_turnover", D, "0.00", "none"), c("days_of_inventory", D, NUM, "none"),
        c("low_cover_area_months", I, NUM, "none"), c("stock_value_dec2025", D, RP, "none"), c("issue", S)]),
    "marketing_incrementality": dict(file="marketing_incrementality", cols=[
        c("marketing_channel", S), c("campaigns", I, NUM, "none"), c("spend", D, RP, "none"),
        c("incremental_revenue", D, RP, "none"), c("incremental_gp", D, RP, "none"),
        c("incremental_roas", D, '0.00"x"', "none"), c("incremental_profit_roi", D, "0%", "none")]),
    "rfm_segments": dict(file="rfm_segments", cols=[
        c("segment", S), c("customers", I, NUM), c("revenue_last_12m", D, RP), c("lifetime_revenue", D, RP),
        c("avg_recency_days", D, NUM, "none"), c("share_customers", D, PCT, "none"),
        c("share_revenue_12m", D, PCT, "none")]),
    "data_tests": dict(file="data_tests", cols=[
        c("test", S), c("severity", S), c("failing_rows", I, NUM, "none"), c("status", S)]),
    "data_quality_log": dict(file="data_quality_log", cols=[
        c("source_table", S, src="table"), c("issue", S), c("rows_affected", I, NUM, "none"), c("action", S)]),
    "quarantine_summary": dict(file="quarantine_summary", cols=[
        c("reject_reason", S), c("n", I, NUM, "none"), c("units", I, NUM, "none")]),
}

RELATIONSHIPS = [
    ("fct_sales", "date_key", "dim_date", "date_key"),
    ("fct_sales", "product_id", "dim_product", "product_id"),
    ("fct_sales", "customer_id", "dim_customer", "customer_id"),
    ("fct_sales", "region_id", "dim_region", "region_id"),
    ("fct_sales", "campaign_id", "dim_campaign", "campaign_id"),
    ("fct_marketing_spend", "campaign_id", "dim_campaign", "campaign_id"),
    ("fct_marketing_spend", "date_key", "dim_date", "date_key"),
    ("fct_inventory_monthly", "product_id", "dim_product", "product_id"),
    ("fct_inventory_monthly", "snapshot_month", "dim_date", "date_key"),
    ("inventory_health", "product_id", "dim_product", "product_id"),
]

X2 = '0.00"x"'
PP = '+0.0%;-0.0%;0.0%'
# (folder, nama, DAX, format)
MEASURES = [
    ("Penjualan", "Net Revenue", "SUM ( fct_sales[net_revenue] )", RP),
    ("Penjualan", "Gross Revenue", "SUM ( fct_sales[gross_revenue] )", RP),
    ("Penjualan", "COGS", "SUM ( fct_sales[cogs] )", RP),
    ("Penjualan", "Gross Profit", "SUM ( fct_sales[gross_profit] )", RP),
    ("Penjualan", "Gross Margin %", "DIVIDE ( [Gross Profit], [Net Revenue] )", PCT),
    ("Penjualan", "Orders", "DISTINCTCOUNT ( fct_sales[order_id] )", NUM),
    ("Penjualan", "Order Lines", "COUNTROWS ( fct_sales )", NUM),
    ("Penjualan", "Loss-making Lines", "SUM ( fct_sales[is_loss_line] )", NUM),
    ("Penjualan", "Active Customers", "DISTINCTCOUNT ( fct_sales[customer_id] )", NUM),
    ("Penjualan", "Units Sold", "SUM ( fct_sales[quantity] )", NUM),
    ("Penjualan", "AOV", "DIVIDE ( [Net Revenue], [Orders] )", RP),
    ("Penjualan", "Discount Rate %", "DIVIDE ( SUM ( fct_sales[discount_amount] ), [Gross Revenue] )", PCT),
    ("Penjualan", "Revenue Rank",
     "IF ( HASONEVALUE ( dim_product[product_name] ), RANKX ( ALLSELECTED ( dim_product[product_name] ), [Net Revenue] ) )", "0"),
    ("Penjualan", "GP Rank",
     "IF ( HASONEVALUE ( dim_product[product_name] ), RANKX ( ALLSELECTED ( dim_product[product_name] ), [Gross Profit] ) )", "0"),
    ("Year over Year", "Net Revenue PY", "CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( dim_date[date_key] ) )", RP),
    ("Year over Year", "Gross Profit PY", "CALCULATE ( [Gross Profit], SAMEPERIODLASTYEAR ( dim_date[date_key] ) )", RP),
    ("Year over Year", "Gross Margin PY", "DIVIDE ( [Gross Profit PY], [Net Revenue PY] )", PCT),
    ("Year over Year", "Revenue YoY %", "DIVIDE ( [Net Revenue] - [Net Revenue PY], [Net Revenue PY] )", PP),
    ("Year over Year", "GP YoY %", "DIVIDE ( [Gross Profit] - [Gross Profit PY], [Gross Profit PY] )", PP),
    ("Year over Year", "Gross Margin Change (pp)",
     "IF ( NOT ISBLANK ( [Net Revenue PY] ), [Gross Margin %] - [Gross Margin PY] )", PP),
    ("Marketing", "Marketing Spend", "SUM ( fct_marketing_spend[spend_idr] )", RP),
    ("Marketing", "Impressions", "SUM ( fct_marketing_spend[impressions] )", NUM),
    ("Marketing", "Clicks", "SUM ( fct_marketing_spend[clicks] )", NUM),
    ("Marketing", "CTR %", "DIVIDE ( [Clicks], [Impressions] )", "0.00%"),
    ("Marketing", "Attributed Revenue", "CALCULATE ( [Net Revenue], NOT ISBLANK ( fct_sales[campaign_id] ) )", RP),
    ("Marketing", "Attributed GP", "CALCULATE ( [Gross Profit], NOT ISBLANK ( fct_sales[campaign_id] ) )", RP),
    ("Marketing", "Attributed Orders", "CALCULATE ( [Orders], NOT ISBLANK ( fct_sales[campaign_id] ) )", NUM),
    ("Marketing", "ROAS", "DIVIDE ( [Attributed Revenue], [Marketing Spend] )", X2),
    ("Marketing", "Breakeven ROAS", "DIVIDE ( [Attributed Revenue], [Attributed GP] )", X2),
    ("Marketing", "Profit ROI %", "DIVIDE ( [Attributed GP] - [Marketing Spend], [Marketing Spend] )", "0%"),
    ("Target", "Sales Target",
     "CALCULATE ( SUM ( fct_sales_target[sales_target_idr] ), "
     "TREATAS ( VALUES ( dim_date[year_month] ), fct_sales_target[year_month] ), "
     "TREATAS ( VALUES ( dim_region[sales_area] ), fct_sales_target[sales_area] ), "
     "TREATAS ( VALUES ( dim_product[category] ), fct_sales_target[category] ) )", RP),
    ("Target", "Target Achievement %", "DIVIDE ( [Net Revenue], [Sales Target] )", PCT),
    ("Target", "Target Gap", "[Net Revenue] - [Sales Target]", RP),
    ("Persediaan", "Units Shipped", "SUM ( fct_inventory_monthly[shipped_qty] )", NUM),
    ("Persediaan", "Closing Stock (units)",
     "VAR lastMonth = MAX ( fct_inventory_monthly[snapshot_month] ) RETURN "
     "CALCULATE ( SUM ( fct_inventory_monthly[closing_qty] ), fct_inventory_monthly[snapshot_month] = lastMonth )", NUM),
    ("Persediaan", "Stock Value Dec 2025", "SUM ( inventory_health[stock_value_dec2025] )", RP),
    ("Persediaan", "Overstock SKUs",
     "CALCULATE ( COUNTROWS ( inventory_health ), inventory_health[issue] = \"Overstock (>180 hari stok)\" ) + 0", NUM),
    ("Persediaan", "Overstock Value",
     "CALCULATE ( [Stock Value Dec 2025], inventory_health[issue] = \"Overstock (>180 hari stok)\" )", RP),
    ("Persediaan", "Stockout Risk SKUs",
     "CALCULATE ( COUNTROWS ( inventory_health ), inventory_health[issue] = \"Risiko stockout\" ) + 0", NUM),
    ("Pelanggan", "RFM Customers", "SUM ( rfm_segments[customers] )", NUM),
    ("Pelanggan", "RFM Revenue 12m", "SUM ( rfm_segments[revenue_last_12m] )", RP),
    ("Pelanggan", "At Risk Customers",
     "CALCULATE ( COUNTROWS ( dim_customer ), dim_customer[rfm_segment] = \"At Risk\" )", NUM),
    ("Analisis", "GP Bridge Value",
     "CALCULATE ( SUM ( gp_bridge[value] ), TREATAS ( VALUES ( dim_product[category] ), gp_bridge[category] ) )", RP),
    ("Analisis", "Actual Revenue (monthly)", "SUM ( forecast_monthly[actual] )", RP),
    ("Analisis", "Backtest Prediction", "SUM ( forecast_monthly[backtest_pred] )", RP),
    ("Analisis", "Forecast", "SUM ( forecast_monthly[forecast] )", RP),
    ("Analisis", "Best Backtest MAPE", "MIN ( forecast_backtest[mape] )", PCT),
    ("Kualitas Data", "Tests Passed", "CALCULATE ( COUNTROWS ( data_tests ), data_tests[status] = \"PASS\" ) + 0", NUM),
    ("Kualitas Data", "Tests Warning", "CALCULATE ( COUNTROWS ( data_tests ), data_tests[status] = \"WARN\" ) + 0", NUM),
    ("Kualitas Data", "Tests Failed", "CALCULATE ( COUNTROWS ( data_tests ), data_tests[status] = \"FAIL\" ) + 0", NUM),
    ("Kualitas Data", "Quarantined Rows", "SUM ( quarantine_summary[n] )", NUM),
    ("Kualitas Data", "Quarantined Units", "SUM ( quarantine_summary[units] )", NUM),
]
M_TBL = "_Measures"

M_TYPES = {S: "type text", I: "Int64.Type", D: "type number", T: "type date"}


def q(name: str) -> str:
    """Quote nama objek TMDL bila perlu."""
    if name.replace("_", "a").isalnum() and not name[0].isdigit() and name.lower() not in {"table", "column", "measure"}:
        return name
    return "'" + name.replace("'", "''") + "'"


def table_tmdl(tname: str, spec: dict) -> str:
    L = [f"table {q(tname)}", f"\tlineageTag: {gid('t', tname)}"]
    if spec.get("date_table"):
        L.append("\tdataCategory: Time")
    if spec.get("hidden"):
        L.append("\tisHidden")
    L.append("")
    for col in spec["cols"]:
        L.append(f"\tcolumn {q(col['name'])}")
        L.append(f"\t\tdataType: {col['typ']}")
        if col["key"]:
            L.append("\t\tisKey")
        if col["hidden"]:
            L.append("\t\tisHidden")
        fmt = col["fmt"] or ("yyyy-mm-dd" if col["typ"] == T else None)
        if fmt:
            L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tlineageTag: {gid('c', tname, col['name'])}")
        L.append(f"\t\tsummarizeBy: {col['summ']}")
        L.append(f"\t\tsourceColumn: {col['name']}")
        if col["sort_by"]:
            L.append(f"\t\tsortByColumn: {q(col['sort_by'])}")
        L.append("")
        L.append("\t\tannotation SummarizationSetBy = User")
        if col["typ"] == T:
            L.append("")
            L.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        L.append("")

    select = ", ".join(f'"{col["src"]}"' for col in spec["cols"])
    types = ", ".join(f'{{"{col["src"]}", {M_TYPES[col["typ"]]}}}' for col in spec["cols"])
    renames = [f'{{"{col["src"]}", "{col["name"]}"}}' for col in spec["cols"] if col["src"] != col["name"]]
    m = [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "{spec["file"]}.csv"), '
        "[Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Selected = Table.SelectColumns(Promoted, {{{select}}}),",
        '    EmptyToNull = Table.TransformColumns(Selected, {}, each if _ = "" then null else _),',
        f'    Typed = Table.TransformColumnTypes(EmptyToNull, {{{types}}}, "en-US")'
        + ("," if renames else ""),
    ]
    if renames:
        m.append(f"    Renamed = Table.RenameColumns(Typed, {{{', '.join(renames)}}})")
    m += ["in", "    " + ("Renamed" if renames else "Typed")]
    L.append(f"\tpartition {q(tname)} = m")
    L.append("\t\tmode: import")
    L.append("\t\tsource =")
    L += ["\t\t\t\t" + line for line in m]
    L.append("")
    L.append("\tannotation PBI_ResultType = Table")
    L.append("")
    return "\n".join(L)


def measures_tmdl() -> str:
    L = [f"table {M_TBL}", f"\tlineageTag: {gid('t', M_TBL)}", ""]
    for folder, name, dax, fmt in MEASURES:
        L.append(f"\tmeasure {q(name)} = {dax}")
        L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tdisplayFolder: {folder}")
        L.append(f"\t\tlineageTag: {gid('m', name)}")
        L.append("")
    L += [
        "\tcolumn Value",
        "\t\tdataType: int64",
        "\t\tisHidden",
        "\t\tformatString: 0",
        f"\t\tlineageTag: {gid('c', M_TBL, 'Value')}",
        "\t\tsummarizeBy: none",
        "\t\tisNameInferred",
        "\t\tsourceColumn: [Value]",
        "",
        "\t\tannotation SummarizationSetBy = User",
        "",
        f"\tpartition {M_TBL} = calculated",
        "\t\tmode: import",
        '\t\tsource = ROW ( "Value", 0 )',
        "",
        "\tannotation PBI_Id = " + short_id("measures-table"),
        "",
    ]
    return "\n".join(L)


def write_semantic_model() -> None:
    if SM_DIR.exists():
        shutil.rmtree(SM_DIR)
    d = SM_DIR / "definition"
    (d / "tables").mkdir(parents=True)

    (SM_DIR / "definition.pbism").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}}, indent=2), encoding="utf-8")

    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n\n", encoding="utf-8")

    order = [M_TBL] + list(TABLES)
    model = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        "annotation PBI_QueryOrder = " + json.dumps(["DataFolder"] + list(TABLES)),
        "",
        'annotation PBI_ProTooling = ["DevMode"]',
        "",
    ] + [f"ref table {q(t)}" for t in order] + [""]
    (d / "model.tmdl").write_text("\n".join(model), encoding="utf-8")

    folder = str(DATA_DIR) + "\\"
    (d / "expressions.tmdl").write_text(
        f'expression DataFolder = "{folder}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        f"\tlineageTag: {gid('e', 'DataFolder')}\n\n"
        "\tannotation PBI_ResultType = Text\n\n", encoding="utf-8")

    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f"relationship {gid('r', ft, fc, tt)}", f"\tfromColumn: {q(ft)}.{q(fc)}",
                f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
    (d / "relationships.tmdl").write_text("\n".join(rel), encoding="utf-8")

    (d / "tables" / f"{M_TBL}.tmdl").write_text(measures_tmdl(), encoding="utf-8")
    for tname, spec in TABLES.items():
        (d / "tables" / f"{tname}.tmdl").write_text(table_tmdl(tname, spec), encoding="utf-8")


# --------------------------------------------------------------------------------------
# 2. Report (PBIR)
# --------------------------------------------------------------------------------------
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
VC_SCHEMA = f"{SCHEMA}/visualContainer/2.11.0/schema.json"
NAVY, TEAL, ORANGE, RED, GREEN, INK, MUTED = "#1F2A44", "#0F7C8C", "#E07A1F", "#C0392B", "#2E8B57", "#1F2A44", "#5B6475"
W, H = 1280, 720


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": M_TBL}}, "Property": name}}


def sum_(entity, prop):
    return {"Aggregation": {"Expression": col(entity, prop), "Function": 0}}


def ref(field):
    if "Measure" in field:
        m = field["Measure"]
        return f"{m['Expression']['SourceRef']['Entity']}.{m['Property']}", m["Property"]
    if "Column" in field:
        cc = field["Column"]
        return f"{cc['Expression']['SourceRef']['Entity']}.{cc['Property']}", cc["Property"]
    cc = field["Aggregation"]["Expression"]["Column"]
    p = f"{cc['Expression']['SourceRef']['Entity']}.{cc['Property']}"
    return f"Sum({p})", f"Sum of {cc['Property']}"


def proj(field, display=None):
    qr, native = ref(field)
    p = {"field": field, "queryRef": qr, "nativeQueryRef": native}
    if display:
        p["displayName"] = display
    return p


class Page:
    def __init__(self, key: str, title: str):
        self.name = short_id("page", key)
        self.key = key
        self.title = title
        self.visuals: list[dict] = []
        self.interactions: list[dict] = []
        self.z = 0

    def add(self, vtype, x, y, w, h, roles=None, title=None, objects=None, sort=None,
            container=None, filters=None, key=None):
        self.z += 1
        name = short_id("visual", self.key, key or f"{vtype}{self.z}")
        visual: dict = {"visualType": vtype}
        if roles:
            visual["query"] = {"queryState": {r: {"projections": [proj(*f) if isinstance(f, tuple) else proj(f)
                                                                    for f in fs]} for r, fs in roles.items()}}
            if sort:
                visual["query"]["sortDefinition"] = {
                    "sort": [{"field": f, "direction": d} for f, d in sort], "isDefaultSort": True}
        if objects:
            visual["objects"] = objects
        vco = dict(container or {})
        if title is not None:
            vco["title"] = [{"properties": {"show": lit(True), "text": lit(title)}}]
        elif vtype not in ("textbox", "shape"):
            vco.setdefault("title", [{"properties": {"show": lit(False)}}])
        if vco:
            visual["visualContainerObjects"] = vco
        v = {"$schema": VC_SCHEMA, "name": name,
             "position": {"x": x, "y": y, "z": self.z * 1000, "width": w, "height": h, "tabOrder": self.z * 1000},
             "visual": visual}
        if filters:
            v["filterConfig"] = {"filters": filters}
        self.visuals.append(v)
        return name

    # ---- komponen yang dipakai berulang ----
    def header(self, subtitle: str):
        runs = [
            {"textRuns": [{"value": "PT Nusantara Consumer Goods  |  " + self.title,
                           "textStyle": {"fontWeight": "bold", "fontSize": "18pt", "color": "#FFFFFF"}}]},
            {"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "10pt", "color": "#C9D3E6"}}]},
        ]
        self.add("textbox", 0, 0, W, 64, key="header",
                 objects={"general": [{"properties": {"paragraphs": runs}}]},
                 container={"background": [{"properties": {"show": lit(True), "color": color(NAVY),
                                                            "transparency": lit(0.0)}}],
                            "border": [{"properties": {"show": lit(False)}}],
                            "dropShadow": [{"properties": {"show": lit(False)}}]})

    def insight(self, x, y, w, h, lines: list[str], key="insight"):
        paras = [{"textRuns": [{"value": "Insight utama", "textStyle": {"fontWeight": "bold", "fontSize": "11pt",
                                                                       "color": TEAL}}]}]
        paras += [{"textRuns": [{"value": "•  " + t, "textStyle": {"fontSize": "10pt", "color": INK}}]} for t in lines]
        self.add("textbox", x, y, w, h, key=key, objects={"general": [{"properties": {"paragraphs": paras}}]},
                 container={"background": [{"properties": {"show": lit(True), "color": color("#FFFFFF"),
                                                            "transparency": lit(0.0)}}]})

    def slicer(self, x, y, w, h, field, label, default=None, single=False, key=None):
        objects = {"data": [{"properties": {"mode": lit("Dropdown")}}],
                   "header": [{"properties": {"show": lit(True)}}]}
        if single:
            objects["selection"] = [{"properties": {"strictSingleSelect": lit(True)}}]
        if default is not None:
            ent, prop = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
            objects["general"] = [{"properties": {"filter": {"filter": {
                "Version": 2, "From": [{"Name": "s", "Entity": ent, "Type": 0}],
                "Where": [{"Condition": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": prop}}],
                    "Values": [[{"Literal": {"Value": f"{default}L" if isinstance(default, int) else f"'{default}'"}}]]}}}]}}}}]
        return self.add("slicer", x, y, w, h, roles={"Values": [(field, label)]}, objects=objects, key=key)

    def card(self, x, y, w, h, measure, label):
        return self.add("card", x, y, w, h, roles={"Values": [(meas(measure), label)]}, key=f"card-{measure}",
                        objects={"labels": [{"properties": {"fontSize": lit(20.0), "color": color(NAVY)}}],
                                 "categoryLabels": [{"properties": {"fontSize": lit(10.0), "color": color(MUTED)}}]})

    def no_filter(self, source, *targets):
        self.interactions += [{"source": source, "target": t, "type": "NoFilter"} for t in targets]


def std_slicers(p: Page, y=72, year=True, area=True, category=True, channel=True, default_year=2025):
    """Baris slicer standar di kiri; return nama slicer tahun dan x setelah slicer terakhir."""
    x, names = 16, {}
    specs = []
    if year:
        specs.append(("year", col("dim_date", "year"), "Tahun", default_year, True))
    if area:
        specs.append(("area", col("dim_region", "sales_area"), "Area", None, False))
    if category:
        specs.append(("category", col("dim_product", "category"), "Kategori", None, False))
    if channel:
        specs.append(("channel", col("fct_sales", "sales_channel"), "Channel penjualan", None, False))
    for key, field, label, default, single in specs:
        names[key] = p.slicer(x, y, 150, 56, field, label, default=default, single=single, key=f"slicer-{key}")
        x += 158
    return names, x


def cards_row(p: Page, y, items, x0=16, x1=W - 16, h=88):
    gap = 8
    w = (x1 - x0 - gap * (len(items) - 1)) / len(items)
    for i, (m, label) in enumerate(items):
        p.card(round(x0 + i * (w + gap)), y, round(w), h, m, label)


def build_pages() -> list[Page]:
    pages = []

    # 1. Executive overview ------------------------------------------------------------
    p = Page("overview", "Executive Overview")
    p.header("Revenue naik, tetapi margin tergerus. Data simulasi 2024-2025 (fiktif) untuk portofolio.")
    sl, xr = std_slicers(p)
    p.insight(xr + 8, 72, W - 16 - xr - 8, 56, [
        "Revenue 2025 +18,0% YoY, tetapi gross profit hanya +10,3%: gross margin turun dari 21,4% ke 20,0%.",
    ])
    cards_row(p, 136, [("Net Revenue", "Net revenue (Rp)"), ("Gross Profit", "Gross profit (Rp)"),
                       ("Gross Margin %", "Gross margin"), ("Revenue YoY %", "Revenue YoY"),
                       ("GP YoY %", "Gross profit YoY"), ("Active Customers", "Pelanggan aktif")])
    trend = p.add("lineClusteredColumnComboChart", 16, 232, 760, 236, key="trend",
                  title="Tren bulanan: net revenue vs gross margin (2024-2025)",
                  roles={"Category": [(col("dim_date", "year_month"), "Bulan")],
                         "Y": [(meas("Net Revenue"), "Net revenue")],
                         "Y2": [(meas("Gross Margin %"), "Gross margin")]},
                  sort=[(col("dim_date", "year_month"), "Ascending")])
    bridge = p.add("waterfallChart", 784, 232, 480, 236, key="bridge",
                   title="Gross profit bridge 2024 → 2025",
                   roles={"Category": [(col("gp_bridge", "step"), "Faktor")],
                          "Y": [(meas("GP Bridge Value"), "Gross profit")]},
                   sort=[(col("gp_bridge", "step"), "Ascending")])
    p.no_filter(sl["year"], trend, bridge)
    p.add("clusteredBarChart", 16, 476, 410, 228, key="cat-rev",
          title="Net revenue & gross profit per kategori",
          roles={"Category": [(col("dim_product", "category"), "Kategori")],
                 "Y": [(meas("Net Revenue"), "Net revenue"), (meas("Gross Profit"), "Gross profit")]},
          sort=[(meas("Net Revenue"), "Descending")])
    p.add("clusteredColumnChart", 434, 476, 410, 228, key="channel",
          title="Net revenue per channel penjualan",
          roles={"Category": [(col("fct_sales", "sales_channel"), "Channel")],
                 "Y": [(meas("Net Revenue"), "Net revenue")]},
          sort=[(meas("Net Revenue"), "Descending")])
    p.add("tableEx", 852, 476, 412, 228, key="cat-table", title="Ringkasan kategori",
          roles={"Values": [(col("dim_product", "category"), "Kategori"), (meas("Net Revenue"), "Revenue"),
                            (meas("Revenue YoY %"), "YoY"), (meas("Gross Margin %"), "GM"),
                            (meas("Gross Margin Change (pp)"), "Δ GM")]},
          sort=[(meas("Net Revenue"), "Descending")])
    pages.append(p)

    # 2. Produk & harga -----------------------------------------------------------------
    p = Page("product", "Produk, Harga & Diskon")
    p.header("Kategori dan produk mana yang omzetnya besar tetapi marginnya tipis? Apakah diskon menguntungkan?")
    sl, xr = std_slicers(p)
    p.insight(xr + 8, 72, W - 16 - xr - 8, 56, [
        "Beverage: biaya naik 10% vs harga 3%, margin 8,2% → 2,4%. Diskon ≥20% hanya menyisakan margin 12,8%.",
    ])
    p.add("scatterChart", 16, 136, 620, 300, key="scatter",
          title="Produk: net revenue vs gross margin",
          roles={"Category": [(col("dim_product", "product_name"), "Produk")],
                 "Series": [(col("dim_product", "category"), "Kategori")],
                 "X": [(meas("Net Revenue"), "Net revenue")],
                 "Y": [(meas("Gross Margin %"), "Gross margin")]})
    p.add("clusteredBarChart", 644, 136, 620, 300, key="gm-cat",
          title="Gross margin per kategori: tahun terpilih vs tahun sebelumnya",
          roles={"Category": [(col("dim_product", "category"), "Kategori")],
                 "Y": [(meas("Gross Margin %"), "Gross margin"), (meas("Gross Margin PY"), "Gross margin PY")]},
          sort=[(meas("Gross Margin %"), "Descending")])
    p.add("lineClusteredColumnComboChart", 16, 444, 480, 260, key="discount",
          title="Band diskon: revenue vs gross margin",
          roles={"Category": [(col("fct_sales", "discount_band"), "Band diskon")],
                 "Y": [(meas("Net Revenue"), "Net revenue")],
                 "Y2": [(meas("Gross Margin %"), "Gross margin")]},
          sort=[(col("fct_sales", "discount_band"), "Ascending")])
    p.add("tableEx", 504, 444, 760, 260, key="top-products",
          title="Produk: peringkat revenue vs peringkat profit",
          roles={"Values": [(col("dim_product", "product_name"), "Produk"), (col("dim_product", "category"), "Kategori"),
                            (meas("Net Revenue"), "Net revenue"), (meas("Gross Margin %"), "GM"),
                            (meas("Discount Rate %"), "Diskon"), (meas("Revenue Rank"), "Rank revenue"),
                            (meas("GP Rank"), "Rank profit")]},
          sort=[(meas("Net Revenue"), "Descending")])
    pages.append(p)

    # 3. Marketing ----------------------------------------------------------------------
    p = Page("marketing", "Efektivitas Marketing")
    p.header("Channel marketing mana yang menghasilkan profit, bukan hanya omzet? Atribusi last-touch via kode promo.")
    sl = {"year": p.slicer(16, 72, 150, 56, col("dim_date", "year"), "Tahun", key="slicer-year"),
          "mch": p.slicer(174, 72, 150, 56, col("dim_campaign", "marketing_channel"), "Channel marketing",
                          key="slicer-mch"),
          "tcat": p.slicer(332, 72, 150, 56, col("dim_campaign", "target_category"), "Kategori target",
                           key="slicer-tcat")}
    p.insight(490, 72, W - 16 - 490, 56, [
        "ROAS tinggi belum tentu untung: Trade Promo ROAS 3,2x tetapi profit ROI −48% (ROAS impas 6,2x). Ukur dengan profit ROI.",
    ])
    cards_row(p, 136, [("Marketing Spend", "Marketing spend (Rp)"), ("Attributed Revenue", "Revenue teratribusi"),
                       ("Attributed GP", "GP teratribusi"), ("ROAS", "ROAS"), ("Breakeven ROAS", "ROAS impas"),
                       ("Profit ROI %", "Profit ROI")])
    p.add("tableEx", 16, 232, 760, 228, key="mkt-table", title="Kinerja per channel marketing",
          roles={"Values": [(col("dim_campaign", "marketing_channel"), "Channel"), (meas("Marketing Spend"), "Spend"),
                            (meas("Attributed Revenue"), "Revenue teratribusi"), (meas("Attributed GP"), "GP teratribusi"),
                            (meas("ROAS"), "ROAS"), (meas("Breakeven ROAS"), "ROAS impas"),
                            (meas("Profit ROI %"), "Profit ROI")]},
          sort=[(meas("Marketing Spend"), "Descending")])
    p.add("clusteredBarChart", 784, 232, 480, 228, key="roi", title="Profit ROI per channel marketing",
          roles={"Category": [(col("dim_campaign", "marketing_channel"), "Channel")],
                 "Y": [(meas("Profit ROI %"), "Profit ROI")]},
          sort=[(meas("Profit ROI %"), "Descending")])
    inc = p.add("tableEx", 16, 468, 620, 236, key="incrementality",
                title="Estimasi inkremental (difference-in-differences, 2024-2025)",
                roles={"Values": [(col("marketing_incrementality", "marketing_channel"), "Channel"),
                                  (col("marketing_incrementality", "campaigns"), "Kampanye"),
                                  (col("marketing_incrementality", "spend"), "Spend"),
                                  (col("marketing_incrementality", "incremental_revenue"), "Revenue inkremental"),
                                  (col("marketing_incrementality", "incremental_gp"), "GP inkremental"),
                                  (col("marketing_incrementality", "incremental_profit_roi"), "Profit ROI inkremental")]})
    p.no_filter(sl["year"], inc)
    p.add("lineClusteredColumnComboChart", 644, 468, 620, 236, key="spend-trend",
          title="Spend bulanan vs ROAS",
          roles={"Category": [(col("dim_date", "year_month"), "Bulan")],
                 "Y": [(meas("Marketing Spend"), "Spend")], "Y2": [(meas("ROAS"), "ROAS")]},
          sort=[(col("dim_date", "year_month"), "Ascending")])
    pages.append(p)

    # 4. Area & pelanggan -----------------------------------------------------------------
    p = Page("area", "Area & Pelanggan")
    p.header("Area mana yang tumbuh dan mana yang gagal mencapai target? Siapa pelanggan paling bernilai dan berisiko hilang?")
    sl, xr = std_slicers(p, area=False)
    p.insight(xr + 8, 72, W - 16 - xr - 8, 56, [
        "Sulawesi (128% target) dan Jawa Timur (124%) melampaui target; Sumatera hanya 91%. 352 pelanggan At Risk bernilai Rp 4,02 M/tahun.",
    ])
    p.add("clusteredBarChart", 16, 136, 400, 280, key="achv", title="Pencapaian target per area",
          roles={"Category": [(col("dim_region", "sales_area"), "Area")],
                 "Y": [(meas("Target Achievement %"), "Pencapaian target")]},
          sort=[(meas("Target Achievement %"), "Descending")])
    p.add("clusteredColumnChart", 424, 136, 420, 280, key="rev-target", title="Net revenue vs target per area",
          roles={"Category": [(col("dim_region", "sales_area"), "Area")],
                 "Y": [(meas("Net Revenue"), "Net revenue"), (meas("Sales Target"), "Target")]},
          sort=[(meas("Net Revenue"), "Descending")])
    p.add("tableEx", 852, 136, 412, 280, key="area-table", title="Ringkasan area",
          roles={"Values": [(col("dim_region", "sales_area"), "Area"), (meas("Net Revenue"), "Revenue"),
                            (meas("Revenue YoY %"), "YoY"), (meas("Target Achievement %"), "Target"),
                            (meas("Gross Margin %"), "GM")]},
          sort=[(meas("Revenue YoY %"), "Descending")])
    rfm1 = p.add("clusteredColumnChart", 16, 424, 420, 280, key="rfm-cust",
                 title="Segmen RFM: jumlah pelanggan",
                 roles={"Category": [(col("rfm_segments", "segment"), "Segmen")],
                        "Y": [(meas("RFM Customers"), "Pelanggan")]},
                 sort=[(meas("RFM Customers"), "Descending")])
    rfm2 = p.add("donutChart", 444, 424, 360, 280, key="rfm-share",
                 title="Porsi revenue 12 bulan terakhir per segmen",
                 roles={"Category": [(col("rfm_segments", "segment"), "Segmen")],
                        "Y": [(meas("RFM Revenue 12m"), "Revenue 12 bulan")]})
    rfm3 = p.add("tableEx", 812, 424, 452, 280, key="rfm-table", title="Detail segmen RFM (per Des 2025)",
                 roles={"Values": [(col("rfm_segments", "segment"), "Segmen"),
                                   (sum_("rfm_segments", "customers"), "Pelanggan"),
                                   (sum_("rfm_segments", "revenue_last_12m"), "Revenue 12 bln"),
                                   (col("rfm_segments", "share_revenue_12m"), "Porsi revenue"),
                                   (col("rfm_segments", "avg_recency_days"), "Recency (hari)")]},
                 sort=[(sum_("rfm_segments", "revenue_last_12m"), "Descending")])
    pages.append(p)

    # 5. Persediaan ---------------------------------------------------------------------
    p = Page("inventory", "Kesehatan Persediaan")
    p.header("Produk mana yang berisiko kehabisan stok atau menumpuk di gudang? Kondisi stok 2025.")
    sl = {"year": p.slicer(16, 72, 150, 56, col("dim_date", "year"), "Tahun", default=2025, single=True,
                           key="slicer-year"),
          "category": p.slicer(174, 72, 150, 56, col("dim_product", "category"), "Kategori", key="slicer-category")}
    p.insight(332, 72, W - 16 - 332, 56, [
        "Produk hero (Mie Instan Goreng, Sabun Mandi Batang, Teh Melati Botol) hanya punya stok ±16-19 hari; 9 SKU overstock >180 hari.",
    ])
    cards_row(p, 136, [("Stock Value Dec 2025", "Nilai stok Des 2025 (Rp)"), ("Overstock SKUs", "SKU overstock"),
                       ("Overstock Value", "Nilai stok overstock (Rp)"), ("Stockout Risk SKUs", "SKU risiko stockout"),
                       ("Units Shipped", "Karton terkirim")])
    p.add("lineClusteredColumnComboChart", 16, 232, 620, 228, key="stock-trend",
          title="Karton terkirim vs stok akhir per bulan",
          roles={"Category": [(col("dim_date", "year_month"), "Bulan")],
                 "Y": [(meas("Units Shipped"), "Karton terkirim")],
                 "Y2": [(meas("Closing Stock (units)"), "Stok akhir")]},
          sort=[(col("dim_date", "year_month"), "Ascending")])
    p.add("barChart", 644, 232, 620, 228, key="stock-value",
          title="Nilai stok Des 2025 per kategori dan status",
          roles={"Category": [(col("inventory_health", "category"), "Kategori")],
                 "Series": [(col("inventory_health", "issue"), "Status")],
                 "Y": [(meas("Stock Value Dec 2025"), "Nilai stok")]},
          sort=[(meas("Stock Value Dec 2025"), "Descending")])
    watch_filter = [{
        "name": short_id("filter", "watchlist"),
        "field": col("inventory_health", "issue"),
        "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "i", "Entity": "inventory_health", "Type": 0}],
                   "Where": [{"Condition": {"Not": {"Expression": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "i"}}, "Property": "issue"}}],
                       "Values": [[{"Literal": {"Value": "'Normal'"}}]]}}}}}]},
    }]
    p.add("tableEx", 16, 468, 1248, 236, key="watchlist", title="Watchlist persediaan 2025",
          roles={"Values": [(col("inventory_health", "product_name"), "Produk"),
                            (col("inventory_health", "category"), "Kategori"),
                            (col("inventory_health", "issue"), "Status"),
                            (col("inventory_health", "units_shipped_2025"), "Terkirim 2025"),
                            (col("inventory_health", "days_of_inventory"), "Days of inventory"),
                            (col("inventory_health", "low_cover_area_months"), "Bulan-area stok tipis"),
                            (col("inventory_health", "stock_value_dec2025"), "Nilai stok Des 2025")]},
          sort=[(col("inventory_health", "issue"), "Descending")], filters=watch_filter)
    pages.append(p)

    # 6. Forecast & kualitas data ---------------------------------------------------------
    p = Page("forecast-dq", "Forecast & Kualitas Data")
    p.header("Proyeksi Q1-2026 dan kesehatan pipeline data (60 data tests, karantina transaksi tidak valid).")
    p.add("lineChart", 16, 72, 820, 292, key="forecast",
          title="Revenue bulanan: aktual, backtest, dan forecast Q1-2026",
          roles={"Category": [(col("forecast_monthly", "year_month"), "Bulan")],
                 "Y": [(meas("Actual Revenue (monthly)"), "Aktual"), (meas("Backtest Prediction"), "Backtest"),
                       (meas("Forecast"), "Forecast")]},
          sort=[(col("forecast_monthly", "year_month"), "Ascending")])
    p.card(844, 72, 204, 88, "Forecast", "Forecast Q1-2026 (Rp)")
    p.card(1060, 72, 204, 88, "Best Backtest MAPE", "MAPE terbaik")
    p.add("tableEx", 844, 168, 420, 196, key="backtest", title="Backtest metode forecast (Okt-Des 2025)",
          roles={"Values": [(col("forecast_backtest", "method"), "Metode"), (col("forecast_backtest", "mape"), "MAPE")]},
          sort=[(col("forecast_backtest", "mape"), "Ascending")])
    cards_row(p, 372, [("Tests Passed", "Test lulus"), ("Tests Warning", "Test warning"),
                       ("Tests Failed", "Test gagal"), ("Quarantined Rows", "Baris dikarantina"),
                       ("Quarantined Units", "Karton dikarantina")], h=80)
    p.add("tableEx", 16, 460, 480, 244, key="quarantine", title="Alasan karantina transaksi",
          roles={"Values": [(col("quarantine_summary", "reject_reason"), "Alasan"),
                            (col("quarantine_summary", "n"), "Baris"), (col("quarantine_summary", "units"), "Karton")]},
          sort=[(col("quarantine_summary", "n"), "Descending")])
    p.add("tableEx", 504, 460, 760, 244, key="dq-log", title="Log kualitas data (ETL)",
          roles={"Values": [(col("data_quality_log", "source_table"), "Tabel"), (col("data_quality_log", "issue"), "Masalah"),
                            (col("data_quality_log", "rows_affected"), "Baris"), (col("data_quality_log", "action"), "Tindakan")]},
          sort=[(col("data_quality_log", "rows_affected"), "Descending")])
    pages.append(p)
    return pages


THEME = {
    "name": "NCG",
    "dataColors": [TEAL, ORANGE, NAVY, "#7FA7B5", GREEN, RED, "#8E6CB0", "#C9A227"],
    "foreground": INK, "foregroundNeutralSecondary": MUTED, "background": "#FFFFFF",
    "tableAccent": TEAL, "good": GREEN, "bad": RED, "neutral": "#C9A227",
    "textClasses": {
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": INK},
        "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": MUTED},
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 20, "color": NAVY},
    },
    "visualStyles": {
        "page": {"*": {"background": [{"color": {"solid": {"color": "#EEF1F6"}}, "transparency": 0}]}},
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": "#DDE2EA"}}, "radius": 6}],
            "padding": [{"top": 6, "bottom": 6, "left": 8, "right": 8}],
        }},
    },
}


def write_report(pages: list[Page]) -> None:
    if RPT_DIR.exists():
        shutil.rmtree(RPT_DIR)
    d = RPT_DIR / "definition"
    (d / "pages").mkdir(parents=True)

    (RPT_DIR / "definition.pbir").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2), encoding="utf-8")

    (d / "version.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2), encoding="utf-8")

    res = RPT_DIR / "StaticResources"
    (res / "SharedResources" / "BaseThemes").mkdir(parents=True)
    (res / "RegisteredResources").mkdir(parents=True)
    base_src = PBI_BIN / "WebView2Resources" / "minerva" / "sharedresources" / "BaseThemes" / f"{BASE_THEME}.json"
    shutil.copy(base_src, res / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json")
    (res / "RegisteredResources" / "NCG_Theme.json").write_text(json.dumps(THEME, indent=2), encoding="utf-8")

    ver = {"visual": "2.11.0", "report": "3.3.0", "page": "2.1.0"}
    (d / "report.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/report/3.3.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": BASE_THEME, "reportVersionAtImport": ver, "type": "SharedResources"},
            "customTheme": {"name": "NCG_Theme.json", "reportVersionAtImport": ver, "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "NCG_Theme.json", "path": "NCG_Theme.json", "type": "CustomTheme"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    }, indent=2), encoding="utf-8")

    (d / "pages" / "pages.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.name for p in pages], "activePageName": pages[0].name}, indent=2), encoding="utf-8")

    for p in pages:
        pd_ = d / "pages" / p.name
        (pd_ / "visuals").mkdir(parents=True)
        page = {"$schema": f"{SCHEMA}/page/2.1.0/schema.json", "name": p.name, "displayName": p.title,
                "displayOption": "FitToPage", "height": H, "width": W}
        if p.interactions:
            page["visualInteractions"] = p.interactions
        (pd_ / "page.json").write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8")
        for v in p.visuals:
            vd = pd_ / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")


def write_pbip() -> None:
    (HERE / f"{NAME}.pbip").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2), encoding="utf-8")
    (HERE / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")


def main() -> None:
    if not (DATA_DIR / "fct_sales.csv").exists():
        raise SystemExit("powerbi/data kosong. Jalankan dulu: python powerbi/prepare_powerbi_data.py")
    write_semantic_model()
    pages = build_pages()
    write_report(pages)
    write_pbip()
    n_vis = sum(len(p.visuals) for p in pages)
    print(f"OK: {len(TABLES) + 1} tabel, {len(RELATIONSHIPS)} relasi, {len(MEASURES)} measure, "
          f"{len(pages)} halaman, {n_vis} visual -> {HERE / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()
