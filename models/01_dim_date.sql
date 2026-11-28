-- dim_date: kalender harian 2024-01-01 s/d 2025-12-31 + penanda musim Ramadan/Lebaran
CREATE TABLE dim_date AS
WITH RECURSIVE d(dt) AS (
    SELECT '2024-01-01'
    UNION ALL
    SELECT date(dt, '+1 day') FROM d WHERE dt < '2025-12-31'
)
SELECT
    dt                                         AS date_key,
    CAST(strftime('%Y', dt) AS INTEGER)        AS year,
    CAST(strftime('%m', dt) AS INTEGER)        AS month,
    strftime('%Y-%m', dt)                      AS year_month,
    'Q' || ((CAST(strftime('%m', dt) AS INTEGER) + 2) / 3) AS quarter,
    CAST(strftime('%w', dt) AS INTEGER)        AS day_of_week,
    CASE WHEN dt BETWEEN '2024-03-11' AND '2024-04-09'
           OR dt BETWEEN '2025-03-01' AND '2025-03-30' THEN 1 ELSE 0 END AS is_ramadan,
    CASE WHEN dt BETWEEN '2024-04-10' AND '2024-04-11'
           OR dt BETWEEN '2025-03-31' AND '2025-04-01' THEN 1 ELSE 0 END AS is_lebaran
FROM d;
