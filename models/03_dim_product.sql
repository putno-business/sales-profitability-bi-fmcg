-- dim_product: master produk + biaya terkini & margin list price
CREATE TABLE dim_product AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.list_price,
    c.unit_cost                                         AS current_unit_cost,
    ROUND(1.0 - c.unit_cost * 1.0 / p.list_price, 4)    AS list_margin_pct
FROM stg_products p
JOIN stg_product_cost_history c
  ON c.product_id = p.product_id AND c.effective_to = '2099-12-31';
