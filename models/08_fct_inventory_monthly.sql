CREATE TABLE fct_inventory_monthly AS
SELECT
    snapshot_month,
    strftime('%Y-%m', snapshot_month) AS year_month,
    warehouse_area,
    product_id,
    opening_qty, received_qty, shipped_qty, closing_qty
FROM stg_inventory;
