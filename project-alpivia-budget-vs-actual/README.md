# Budget vs actual report: Alpivia, 2025

This is a practice project to refresh my finance reporting skills. Alpivia is a made-up IT company and its numbers are not real. The exchange rates are: they are the ECB monthly averages for 2025.

The company planned an EBITDA of EUR 2.77m and made EUR 2.05m. The report shows where the EUR 716k went.

**Short on time?** Read the [one-pager](one_pager/Alpivia_One_Pager.pdf). It takes a couple of minutes.

**Want the full story?** Open the [deck](deck/Alpivia_Deck.pdf). It has 13 slides on what happened, why, and what to decide for 2026.

## What is in the folder
| Folder | What it holds |
|---|---|
| `one_pager` | The project on one page, as a PDF and a Word file |
| `deck` | The same story in 13 slides, as a PowerPoint file and a PDF |
| `output` | The September and December reports as PDFs |
| `excel` | The workbook, its formulas, and a September version with formulas only |
| `data` | Ledger files, budget, billing, headcount and exchange rates |
| `powerquery` | The queries that load and clean the data |
| `vba` | The month-end macro |
| `officescripts` | An optional script that copies flagged lines to the comments sheet |
| `powerbi` | Measures for a dashboard I have not made yet |
| `tests` | Expected results and a list of tests |

## What was wrong with the data
- March had been saved twice.
- A recruiting-fee account was not mapped, so EUR 69k was missing from the costs.
- October had its columns in a different order.
- Some cost-centre codes were untidy in April and September.
- Numbers were in Italian format, and revenue was stored as negative.

Seven checks look for problems like these. If one fails, the macro does not save the PDF.

## Opening the workbook
Put this folder at `C:\Alpivia`, because the queries look for the files there. The macro is in the `vba` folder and has to be imported first.

## Still to do
- Test the workbook and macro in desktop Excel. So far the figures have been checked against a separate Python calculation.
- Make the Power BI version.

The comparison with Reply, Sesa, WIIT, Capgemini and Accenture uses their published 2024 results. Sources are on the `Benchmarks_Peers` sheet.
