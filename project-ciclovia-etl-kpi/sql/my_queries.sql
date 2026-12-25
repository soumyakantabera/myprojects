-- My own queries on the warehouse. Open data/warehouse/ciclovia.db read only and run them one at a time.

-- (a) Net sales by store and year
SELECT s.store_name, d.year, ROUND(SUM(f.net_sales), 0) AS net_sales
FROM fact_sales_daily f
JOIN dim_date d ON d.date = f.date
JOIN dim_store s ON s.store_id = f.store_id
GROUP BY s.store_name, d.year
ORDER BY s.store_name, d.year;

-- (b) The 10 weakest store-days of 2025, with the weather and any holiday
SELECT s.store_name, v.date, d.weekday_name, ROUND(v.net_sales, 0) AS net_sales, w.precip_mm, ROUND(w.temp_c, 1) AS temp_c, d.holiday
FROM v_store_day v
JOIN dim_store s ON s.store_id = v.store_id
JOIN dim_date d ON d.date = v.date
JOIN fact_weather w ON w.city = s.city AND w.date = v.date
WHERE v.year = 2025
ORDER BY v.net_sales
LIMIT 10;

-- (c) Online share of net sales by month
SELECT d.month_key, ROUND(100.0 * SUM(CASE WHEN f.channel = 'Online' THEN f.net_sales ELSE 0 END) / SUM(f.net_sales), 1) AS online_share_pct
FROM fact_sales_daily f
JOIN dim_date d ON d.date = f.date
GROUP BY d.month_key
ORDER BY d.month_key;

-- (d) Weekend share of store sales, using the new is_weekend column
SELECT d.year, ROUND(100.0 * SUM(CASE WHEN d.is_weekend = 1 THEN f.net_sales ELSE 0 END) / SUM(f.net_sales), 1) AS weekend_share_pct
FROM fact_sales_daily f
JOIN dim_date d ON d.date = f.date
WHERE f.channel = 'Store'
GROUP BY d.year;
