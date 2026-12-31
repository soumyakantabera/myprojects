-- Ciclovia warehouse: a small star schema (SQLite)
DROP TABLE IF EXISTS fact_sales_daily; DROP TABLE IF EXISTS fact_orders; DROP TABLE IF EXISTS fact_weather;
DROP TABLE IF EXISTS dim_date; DROP TABLE IF EXISTS dim_store; DROP TABLE IF EXISTS dq_quarantine; DROP TABLE IF EXISTS etl_run_log;
CREATE TABLE dim_date (date TEXT PRIMARY KEY, year INT, month INT, month_key TEXT, weekday INT, weekday_name TEXT, holiday TEXT, is_holiday INT, is_weekend INT);
CREATE TABLE dim_store (store_id TEXT PRIMARY KEY, store_name TEXT, city TEXT, lat REAL, lon REAL, sqm INT, opened TEXT, open_sunday INT);
CREATE TABLE fact_sales_daily (date TEXT, store_id TEXT, channel TEXT, category TEXT, transactions INT, units INT, gross REAL, discounts REAL, returns REAL, net_sales REAL, cost REAL, source_file TEXT);
CREATE TABLE fact_orders (order_id TEXT PRIMARY KEY, date TEXT, status TEXT, country TEXT, shipping_fee REAL, source_file TEXT, net_sales REAL, n_lines INT);
CREATE TABLE fact_weather (date TEXT, city TEXT, precip_mm REAL, temp_c REAL, rain_day INT, weather_source TEXT);
CREATE TABLE dq_quarantine (source_file TEXT, date_raw TEXT, store_raw TEXT, category TEXT, net_raw TEXT, reason TEXT);
CREATE TABLE etl_run_log (run_at TEXT, step TEXT, seconds REAL, note TEXT);
CREATE INDEX ix_sales_date ON fact_sales_daily(date); CREATE INDEX ix_sales_store ON fact_sales_daily(store_id);
