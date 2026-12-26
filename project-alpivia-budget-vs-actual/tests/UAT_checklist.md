# UAT checklist - Alpivia budget vs actual pack

Fictional company, synthetic data. Run each test after the build; write PASS or FAIL and the date. Expected values come from tests/Answer_Key.xlsx (an independent Python calculation of the same files).

| # | Test | How | Expected result | Result |
|---|---|---|---|---|
| 1 | First full refresh | Data > Refresh All with all files in place | Checks 1-7 = OK | |
| 2 | Unmapped account caught | Delete the row 620950 from tMapAccounts; Refresh All; then add it back (620950, Fee selezione personale, Recruiting fees, Other opex, 5) and refresh again | Check 2 = CHECK and FY Other opex = EUR 2,416,945; then check 2 = OK and EUR 2,486,281 | |
| 3 | Duplicate file ignored | Look at qFiles | "GL_export_2025-03 (1).csv" shows Used = FALSE; check 1 stays OK | |
| 4 | Missing month caught | Move GL_export_2025-10.csv out of the folder; Refresh All | Check 1 = CHECK for 2025-10 (0 rows vs 51.0 in the ERP control totals); put it back | |
| 5 | Month selector | Selected_Month = 2025-09 | Revenue YTD EUR 13,401,207 vs EUR 13,579,861; EBITDA YTD EUR 1,801,759 vs EUR 2,094,954; FX effect EUR -58,245; K11 EUR 2,472,295 | |
| 6 | Full year ties to the answer key | Selected_Month = 2025-12 | Every value on KPIs_FY and FY_PnL in Answer_Key.xlsx matches to the euro | |
| 7 | EBITDA bridge | Report rows 18-25 at 2025-12 | Budget EUR 2,765,491, volume -362,678, FX -109,428, direct -253,862, personnel +143,892, other opex -134,281, actual EUR 2,049,134; check row = 0 | |
| 8 | ECB API live | Online, Refresh All | Checks row 12 = "ECB API (live)"; rates equal the cached file to 4 decimals | |
| 9 | ECB API offline fallback | Turn Wi-Fi off, Refresh All | Checks row 12 = "Cached file"; nothing else changes | |
| 10 | Budget control | Change Approved_Budget_Revenue to 18,000,000 | Check 4 = CHECK; set it back to 18,230,000 | |
| 11 | Macro stops on a failed check | Break check 4 again, run RunMonthEndPack | Message "Checks failed", no PDF, Run_Log row "Stopped: checks failed" | |
| 12 | Macro happy path | Fix check 4, run RunMonthEndPack | PDF Alpivia_BvA_Pack_2025-12.pdf in Output_Folder; Run_Log row with the minutes | |
| 13 | Office Script (optional) | Automate > FlagVariancesToCommentary | Every Report line flagged Explain appears once in tCommentary; running it twice adds nothing new | |
| 14 | Power BI ties to Excel | Month slicer = 9, then 12 | EBITDA YTD, FX effect and revenue equal the Excel Report to the euro | |
| 15 | Large variances flagged | Report column H at 2025-09, then 2025-12 | Explain on Revenue, Direct costs, Gross margin, EBITDA, EBIT (September); the same plus Personnel and Other opex (December); D&A never | |
