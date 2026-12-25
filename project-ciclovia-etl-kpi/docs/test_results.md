# Functional test results

Run 2026-12-26T00:17:25: **18/18 passed**

| ID | Test | Result | Evidence |
|---|---|---|---|
| FT01 | POS duplicate rows removed and counted | PASS | 144 duplicate rows removed (2 re-synced days x 6 stores x 6 categories x 2 months = 144) |
| FT02 | Store code variants mapped to the master | PASS | 'mi02 ' and 'Como' mapped; no unknown store |
| FT03 | Corrupt amount quarantined with a reason | PASS | 1 row: unreadable value (date, store or amount) |
| FT04 | Italian number format parsed | PASS | 2.555,52 read as 2555.52 |
| FT05 | Web replay events: latest event kept | PASS | 2 webhook events -> 1 paid order (latest kept) |
| FT06 | Test orders excluded | PASS | 1 of 1 test order (qa@ciclovia.test) removed |
| FT07 | Cancelled and pending orders are not revenue | PASS | 1 of 3 kept (only the paid one should stay) |
| FT08 | UTC timestamp moved to the Rome date | PASS | 2025-07-10T22:30Z -> 11 Jul 2025 in Rome (summer time) |
| FT09 | Refund booked on its date, goods back to stock | PASS | sale +100 on 1 Mar; refund -100 net and -50 cost on 10 Mar |
| FT10 | Like-for-like excludes the Brescia refurbishment month | PASS | BS01 Feb 2025: 7 vs 29 trading days -> not like-for-like |
| FT11 | KPI arithmetic recomputed from the facts | PASS | May 2025: basket 133.1 = net / transactions; online share 11.6% |
| FT12 | Exception view finds the planted outage | PASS | MB01 2025-06-07 flagged 'Unexplained: ask the store'; 1 unexplained day(s) in total (1 with the cached weather) |
| FT13 | Reconciliation and rules all pass | PASS | 12/12 passed |
| FT14 | Every store-day has weather, source recorded | PASS | sources: city_cache 3, fallback_milano_cache 2 |
| FT15 | Weekend flag matches the calendar | PASS | 208 weekend days out of 731 |
| FT16 | Rain effect recomputed from the facts | PASS | same store, month and weekday: 2024 -13.2%, 2025 -13.7% |
| FT17 | A missing month is caught | PASS | June 2025 removed for MI01 -> reported as missing |
| FT18 | Too many unusable rows stop the run | PASS | 10 of 1000 rows accepted, 11 of 1000 refused |
