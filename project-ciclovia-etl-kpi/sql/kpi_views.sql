-- Ciclovia KPI layer: 10 metrics, like-for-like, rain effect and exception views.
-- Tokens like :LFL_ALERT are replaced from src/config.py when the views are created.
DROP VIEW IF EXISTS v_sales;
CREATE VIEW v_sales AS
SELECT f.*, d.year, d.month, d.month_key, d.weekday, d.is_holiday, d.holiday,
       COALESCE(s.city, 'Milano') AS city, w.rain_day, w.precip_mm, w.temp_c
FROM fact_sales_daily f
JOIN dim_date d ON d.date = f.date
LEFT JOIN dim_store s ON s.store_id = f.store_id
LEFT JOIN fact_weather w ON w.date = f.date AND w.city = COALESCE(s.city, 'Milano');   -- online uses Milan weather

DROP VIEW IF EXISTS v_store_day;
CREATE VIEW v_store_day AS
SELECT store_id, date, year, month, month_key, weekday, is_holiday, holiday, MAX(rain_day) AS rain_day, SUM(net_sales) AS net_sales
FROM v_sales WHERE channel = 'Store' GROUP BY store_id, date;

-- Rainy days against dry days of the same store, month and weekday (public holidays left out).
-- A plain rain-vs-dry average also picks up the season and the weekday, so it is kept only as a comparison.
DROP VIEW IF EXISTS v_rain_effect;
CREATE VIEW v_rain_effect AS
SELECT store_id, year, month_key, month_key || '-01' AS month_start, weekday,
       SUM(rain_day) AS rain_days, SUM(1 - rain_day) AS dry_days,
       SUM(CASE WHEN rain_day = 1 THEN net_sales ELSE 0 END) AS rain_net,
       SUM(rain_day) * AVG(CASE WHEN rain_day = 0 THEN net_sales END) AS expected_net
FROM v_store_day WHERE is_holiday = 0
GROUP BY store_id, month_key, weekday
HAVING SUM(rain_day) > 0 AND SUM(1 - rain_day) > 0;

DROP VIEW IF EXISTS v_store_month;
CREATE VIEW v_store_month AS
SELECT store_id, year, month, month_key, SUM(net_sales) AS net_sales, COUNT(*) AS trading_days
FROM v_store_day GROUP BY store_id, year, month;

DROP VIEW IF EXISTS v_lfl_store_month;
CREATE VIEW v_lfl_store_month AS
SELECT c.store_id, c.month_key, c.month, c.net_sales AS net_cy, p.net_sales AS net_py, c.trading_days AS days_cy, p.trading_days AS days_py,
       CASE WHEN p.trading_days IS NULL OR c.trading_days < :LFL_MIN_DAY_RATIO * p.trading_days OR p.trading_days < :LFL_MIN_DAY_RATIO * c.trading_days THEN 0 ELSE 1 END AS is_lfl,
       ROUND(c.net_sales / p.net_sales - 1, 4) AS growth
FROM v_store_month c LEFT JOIN v_store_month p ON p.store_id = c.store_id AND p.year = c.year - 1 AND p.month = c.month
WHERE c.year = (SELECT MAX(year) FROM dim_date);

DROP VIEW IF EXISTS v_kpi_monthly;
CREATE VIEW v_kpi_monthly AS
WITH ch AS (
    SELECT month_key, channel, SUM(net_sales) AS net, SUM(cost) AS cost, SUM(gross) AS gross, SUM(returns) AS ret, SUM(units) AS units, SUM(transactions) AS trx_cat
    FROM v_sales GROUP BY month_key, channel),
ord AS (SELECT substr(date, 1, 7) AS month_key, COUNT(*) AS n FROM fact_orders GROUP BY 1),
trx AS (SELECT c.month_key, c.channel, CASE WHEN c.channel = 'Online' THEN o.n ELSE c.trx_cat END AS trx FROM ch c LEFT JOIN ord o ON o.month_key = c.month_key),
allc AS (
    SELECT c.month_key, c.channel, c.net, c.cost, c.gross, c.ret, c.units, t.trx FROM ch c JOIN trx t ON t.month_key = c.month_key AND t.channel = c.channel
    UNION ALL
    SELECT c.month_key, 'Total', SUM(c.net), SUM(c.cost), SUM(c.gross), SUM(c.ret), SUM(c.units), SUM(t.trx) FROM ch c JOIN trx t ON t.month_key = c.month_key AND t.channel = c.channel GROUP BY c.month_key),
sd AS (SELECT month_key, COUNT(*) AS store_days, SUM(net_sales) AS store_net FROM v_store_day GROUP BY month_key),
lfl AS (SELECT month_key, SUM(net_cy) AS cy, SUM(net_py) AS py FROM v_lfl_store_month WHERE is_lfl = 1 GROUP BY month_key),
onl AS (SELECT c.month_key, c.net AS cy, p.net AS py FROM ch c JOIN ch p ON p.channel = c.channel AND p.month_key = (CAST(substr(c.month_key, 1, 4) AS INT) - 1) || substr(c.month_key, 5) WHERE c.channel = 'Online'),
rain AS (SELECT month_key, SUM(rain_net) / SUM(expected_net) - 1 AS eff FROM v_rain_effect GROUP BY month_key)
SELECT a.month_key, a.channel,
    ROUND(a.net, 2) AS m1_net_sales,
    ROUND(100.0 * (a.net - a.cost) / a.net, 2) AS m2_gross_margin_pct,
    a.trx AS m3_transactions,
    ROUND(a.net / a.trx, 2) AS m4_avg_basket,
    ROUND(1.0 * a.units / a.trx, 2) AS m5_units_per_trx,
    CASE WHEN a.channel = 'Total' THEN ROUND(100.0 * (SELECT net FROM ch WHERE ch.month_key = a.month_key AND ch.channel = 'Online') / a.net, 2) END AS m6_online_share_pct,
    ROUND(100.0 * a.ret / a.gross, 2) AS m7_return_rate_pct,
    CASE WHEN a.channel IN ('Store', 'Total') THEN ROUND(sd.store_net / sd.store_days, 2) END AS m8_sales_per_store_day,
    CASE WHEN a.channel = 'Store' THEN ROUND(100.0 * (l.cy / l.py - 1), 2)
         WHEN a.channel = 'Online' THEN ROUND(100.0 * (o.cy / o.py - 1), 2)
         WHEN a.channel = 'Total' THEN ROUND(100.0 * ((l.cy + o.cy) / (l.py + o.py) - 1), 2) END AS m9_lfl_growth_pct,
    CASE WHEN a.channel IN ('Store', 'Total') THEN ROUND(100.0 * r.eff, 2) END AS m10_rain_day_effect_pct
FROM allc a LEFT JOIN sd ON sd.month_key = a.month_key LEFT JOIN lfl l ON l.month_key = a.month_key
LEFT JOIN onl o ON o.month_key = a.month_key LEFT JOIN rain r ON r.month_key = a.month_key;

DROP VIEW IF EXISTS v_kpi_annual;
CREATE VIEW v_kpi_annual AS
WITH s AS (SELECT year, channel, SUM(net_sales) AS net, SUM(cost) AS cost, SUM(gross) AS gross, SUM(returns) AS ret, SUM(units) AS units, SUM(transactions) AS trx FROM v_sales GROUP BY year, channel),
o AS (SELECT CAST(substr(date, 1, 4) AS INT) AS year, COUNT(*) AS n FROM fact_orders GROUP BY 1),
sd AS (SELECT year, COUNT(*) AS days, SUM(net_sales) AS net, AVG(CASE WHEN rain_day = 1 THEN net_sales END) AS rain_avg, AVG(CASE WHEN rain_day = 0 THEN net_sales END) AS dry_avg FROM v_store_day GROUP BY year),
t AS (SELECT s.year, SUM(s.net) AS net FROM s GROUP BY s.year),
re AS (SELECT year, SUM(rain_net) / SUM(expected_net) - 1 AS eff FROM v_rain_effect GROUP BY year)
SELECT s.year, s.channel, ROUND(s.net, 2) AS net_sales, ROUND(100.0 * (s.net - s.cost) / s.net, 2) AS gross_margin_pct,
       CASE WHEN s.channel = 'Online' THEN o.n ELSE s.trx END AS transactions,
       ROUND(s.net / CASE WHEN s.channel = 'Online' THEN o.n ELSE s.trx END, 2) AS avg_basket,
       ROUND(100.0 * s.net / t.net, 2) AS share_of_total_pct, ROUND(100.0 * s.ret / s.gross, 2) AS return_rate_pct,
       CASE WHEN s.channel = 'Store' THEN ROUND(sd.net / sd.days, 2) END AS sales_per_store_day,
       CASE WHEN s.channel = 'Store' THEN ROUND(100.0 * re.eff, 2) END AS rain_day_effect_pct,
       CASE WHEN s.channel = 'Store' THEN ROUND(100.0 * (sd.rain_avg / sd.dry_avg - 1), 2) END AS rain_day_simple_pct
FROM s JOIN t ON t.year = s.year LEFT JOIN o ON o.year = s.year LEFT JOIN sd ON sd.year = s.year LEFT JOIN re ON re.year = s.year;

DROP VIEW IF EXISTS v_day_anomaly;
CREATE VIEW v_day_anomaly AS
SELECT * FROM (
    SELECT store_id, date, weekday, is_holiday, holiday, rain_day, net_sales,
           AVG(net_sales) OVER w AS avg_8w, COUNT(*) OVER w AS n_8w, net_sales / AVG(net_sales) OVER w AS share
    FROM v_store_day
    WINDOW w AS (PARTITION BY store_id, weekday ORDER BY date ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING))
WHERE n_8w >= 4;

DROP VIEW IF EXISTS v_cat_margin;
CREATE VIEW v_cat_margin AS
WITH m AS (SELECT category, year, month_key, 100.0 * (SUM(net_sales) - SUM(cost)) / SUM(net_sales) AS gm FROM v_sales GROUP BY category, month_key),
b AS (SELECT category, 100.0 * (SUM(net_sales) - SUM(cost)) / SUM(net_sales) AS base_gm FROM v_sales WHERE year = (SELECT MIN(year) FROM dim_date) GROUP BY category)
SELECT m.category, m.month_key, ROUND(m.gm, 2) AS gm, ROUND(b.base_gm, 2) AS base_gm FROM m JOIN b ON b.category = m.category;

DROP VIEW IF EXISTS v_exceptions;
CREATE VIEW v_exceptions AS
SELECT 'Store like-for-like below alert' AS exception, store_id AS item, month_key AS period, ROUND(100.0 * growth, 1) AS value, 'Growth vs same month last year (%)' AS measure, NULL AS likely_cause
FROM v_lfl_store_month WHERE is_lfl = 1 AND growth < :LFL_ALERT
UNION ALL
SELECT 'Day below half of normal', store_id, date, ROUND(100.0 * share, 1), 'Net sales vs 8-week same-weekday average (%)',
       CASE WHEN is_holiday = 1 THEN 'Holiday: ' || holiday WHEN rain_day = 1 THEN 'Rain day' ELSE 'Unexplained: ask the store' END
FROM v_day_anomaly WHERE share < :ANOMALY_SHARE
UNION ALL
SELECT 'Category margin drop', category, month_key, ROUND(gm - base_gm, 1), 'Margin points vs first-year average', NULL FROM v_cat_margin WHERE gm < base_gm - :MARGIN_DROP_PTS
UNION ALL
SELECT 'Data quality: quarantined row', source_file, date_raw, NULL, reason, NULL FROM dq_quarantine;
