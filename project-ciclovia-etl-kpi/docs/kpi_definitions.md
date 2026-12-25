# The 10 metrics

| # | Metric | Definition | SQL column (v_kpi_monthly) |
|---|---|---|---|
| M1 | Net sales | Gross sales - discounts - returns and refunds (EUR) | m1_net_sales |
| M2 | Gross margin % | (Net sales - cost of goods) / net sales | m2_gross_margin_pct |
| M3 | Transactions | Store receipts per category; online distinct orders | m3_transactions |
| M4 | Average basket | Net sales / transactions | m4_avg_basket |
| M5 | Units per transaction | Units / transactions | m5_units_per_trx |
| M6 | Online share % | Online net sales / total net sales | m6_online_share_pct |
| M7 | Return rate % | Returns and refunds / gross sales | m7_return_rate_pct |
| M8 | Sales per store trading day | Store net sales / store-days with sales | m8_sales_per_store_day |
| M9 | Like-for-like growth % | Same month last year; stores only when trading days in both years are within 80% | m9_lfl_growth_pct |
| M10 | Rain-day effect % | Store sales on rain days (1 mm or more) vs dry days of the same store, month and weekday, minus 1. Public holidays left out | m10_rain_day_effect_pct |

**Why M10 compares like with like:** a plain average of rain days vs dry days also picks up the season. It gives -11.5% for 2024 and -17.3% for 2025, which looks as if rain hurt more in 2025. Compared fairly, the two years are close: -16.4% and -17.4%. The plain figure stays in v_kpi_annual as rain_day_simple_pct.

**What M10 cannot prove:** the weather is real, but the sales are synthetic and the rain effect was put into them. It shows that the method works, not how real shops react to rain. In the offline run Bergamo and Como use Milan's weather.

Known limitation: store receipts are reported per category, so a receipt with two categories counts twice in M3 for stores. Online M3 counts distinct orders.
