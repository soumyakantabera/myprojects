# UAT results

Run on 2026-12-28 against data/warehouse/navaro.db and the recalculated Excel pack. Made-up data.

| ID | Story | Requirement | Expected | Actual | Result |
|---|---|---|---|---|---|
| UAT-01 | US-05 | Duplicate lines are removed by business key (invoice + SKU) | 0 duplicate keys in fact_sales | 0 duplicate keys | PASS |
| UAT-02 | US-05 | Both date formats are parsed; no date outside Jan 2025 - Sep 2026 | no nulls, range 2025-01-01 to 2026-09-30 | 0 nulls, 2025-01-01 to 2026-09-30 | PASS |
| UAT-03 | US-06 | Lines with a missing SKU go to quarantine, not to the facts | 41 in quarantine, 0 in fact_sales | 41 in quarantine, 0 in fact_sales | PASS |
| UAT-04 | US-07 | Source total = duplicates removed + quarantined + warehouse | difference within EUR 1 | difference EUR 0.0 | PASS |
| UAT-05 | US-01 | Wide budget is unpivoted to one row per SKU, channel and month | 1,080 rows = 30 SKUs x 3 channels x 12 months | 1,080 rows = 30 x 3 x 12 | PASS |
| UAT-06 | US-02 | Price-volume-mix effects add up to the revenue change | Checks sheet: OK | OK | PASS |
| UAT-07 | US-03 | Excel standard cost variances equal the warehouse total | Checks sheet: OK | OK | PASS |
| UAT-08 | US-08 | Inventory rolls forward: opening + in - out = closing, never negative | 0 negative months, max roll-forward gap 0 | 0 negative, max gap 0 | PASS |
| UAT-09 | US-09 | DSO in the warehouse matches an independent recalculation from raw receivables | difference within 0.1 days | view 53.6, independent 53.6 | PASS |
| UAT-10 | US-10 | Cash calendar ties and flags months below the EUR 1m buffer | Checks OK; December flagged (13th month + VAT advance + loan) | Checks OK; flagged: ['Dec-26'] | PASS |
| UAT-11 | US-04 | The KPIs sheet has the 12 KPIs of the dictionary, and revenue, production variance, EBITDA margin and DSO agree with the database | 12 KPIs, difference below 0.1% | 12 KPIs, largest difference 0.00% | PASS |
| UAT-12 | US-06 | Every product code in the sales is in the product list | 0 unknown codes in fact_sales | 0 unknown codes | PASS |

**12 of 12 passed.**

One defect was found and fixed while building the project. Comparing whole rows found only 53 of the 101 duplicated lines, because the second copy often had a different date format, extra spaces in the customer code or a decimal comma. Duplicates are now removed after cleaning, by invoice number and product code.
