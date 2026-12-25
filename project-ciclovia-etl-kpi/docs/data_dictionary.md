# Data dictionary (SQLite warehouse data/warehouse/ciclovia.db)

| Table | Grain | Key columns |
|---|---|---|
| dim_date | one row per day 2024-2025 | date, year, month, month_key, weekday, holiday, is_holiday, is_weekend (1 for Saturday and Sunday) |
| dim_store | one row per store | store_id, store_name, city, lat, lon, sqm, opened, open_sunday |
| fact_sales_daily | day x store (or ECOM) x category | transactions, units, gross, discounts, returns, net_sales, cost, source_file |
| fact_orders | one row per web order kept | order_id, date (Rome), status, country, net_sales, n_lines |
| fact_weather | day x city | precip_mm, temp_c, rain_day, weather_source (api_live, city_cache, fallback_milano_cache) |
| dq_quarantine | one row per rejected source row | source_file, raw values, reason |
| etl_run_log | one row per step per run | run_at, step, seconds |

Views: v_sales (facts + date + store + weather), v_store_day, v_rain_effect, v_store_month, v_lfl_store_month, v_kpi_monthly, v_kpi_annual, v_day_anomaly, v_cat_margin, v_exceptions.
