# Tests for the Alpivia workbook

Run each test in desktop Excel, then write PASS or FAIL and the date. After a test that changes something, press Ctrl+Z. The expected values come from `tests/Expected_Results.xlsx`, a separate calculation in Python.

| # | Test | How | Expected result | Result |
|---|---|---|---|---|
| 1 | The file opens | Open `excel/Alpivia_BvA_Pack.xlsm` | No repair message, no request to update links. `Start` says OK | PASS, 27 Dec 2026 |
| 2 | Full year | `Control`, month 2025-12 | `Report`: revenue 17,757,894, EBITDA 2,049,134 against 2,765,491 | PASS, 27 Dec 2026 |
| 3 | Another month | `Control`, month 2025-09 | `Report`: revenue 13,401,207, EBITDA 1,801,759, exchange rates -58,245. `KPIs`, K11: 2,472,295 | PASS, 27 Dec 2026 |
| 4 | EBITDA bridge | `Report`, rows 18 to 25, month 2025-12 | Sales -362,678, exchange rates -109,428, direct costs -253,862, personnel +143,892, other opex -134,281, difference left 0 | PASS, 27 Dec 2026 |
| 5 | Repeated file | `Ledger`, filter Status on Repeat | 50 rows of March, with amount 0. The two March files are equal, and the second one, `GL_export_2025-03.csv`, is left out | PASS, 27 Dec 2026 |
| 6 | Account not mapped | `Accounts`, change 620950 to 999999 | Check 2 says CHECK. Other opex falls to 2,416,945 | PASS, 27 Dec 2026 |
| 7 | Month missing | `Ledger`, clear debit, credit and balance of October | Checks 1, 4 and 5 say CHECK | PASS, 27 Dec 2026 |
| 8 | Wrong budget | `Control`, approved revenue budget 18,000,000 | Check 6 says CHECK | PASS, 27 Dec 2026 |
| 9 | Changed posting | `Transactions`, change one amount | Check 4 says CHECK | PASS, 27 Dec 2026 |
| 10 | Missing rate | `Rates`, delete one rate | Check 8 says CHECK, and also 5 and 7 | PASS, 27 Dec 2026 |
| 11 | Flags | `Report`, column H, month 2025-12 | Explain on every line except D&A | PASS, 27 Dec 2026 |
| 12 | Charts | `Charts` | Twelve charts, each next to its data | PASS, 27 Dec 2026 |
| 13 | Macro, all OK | `Control`, click Run month-end pack | A PDF next to the workbook and a new line on `Run_Log` | PASS, 28 Dec 2026 |
| 14 | Macro, a check fails | Repeat test 8, then click Run month-end pack | A message, no PDF, and a line on `Run_Log` | PASS, 28 Dec 2026 |
| 15 | Power BI | Open `powerbi/Alpivia.pbip`, set the path of the workbook, refresh, and choose Sep and then Dec | EBITDA 1.80M for Sep and 2.05M for Dec | PASS, 27 Dec 2026 |

Tests 2 to 11 were also run outside Excel, and gave these results.
