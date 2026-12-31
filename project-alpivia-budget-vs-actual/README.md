<h1><picture><source media="(max-width: 640px)" srcset="../images/banner_alpivia_mobile.svg"><img src="../images/banner_alpivia.svg" width="100%" alt="Alpivia: 2025 budget and actual results. Excel, VBA and Power BI pack on 3,938 transactions and 607 balances: 12 KPIs, and 9 checks before each PDF. Monthly report by hand: 4 hours. With this project: 30 minutes. 1 click saves the report. Both times are estimates."></picture></h1>

<a href="reports/Alpivia_One_Pager.pdf"><img src="../images/button_one_pager.svg" height="36" alt="View one-pager (PDF)"></a>
<a href="reports/Alpivia_One_Pager_IT.pdf"><img src="../images/button_one_pager_it.svg" height="36" alt="View one-pager in Italian (PDF)"></a>
<a href="reports/Alpivia_Brochure.pdf"><img src="../images/button_brochure.svg" height="36" alt="View brochure (PDF)"></a>
<a href="reports/Alpivia_Deck.pdf"><img src="../images/button_presentation.svg" height="36" alt="View presentation (PDF)"></a>
<a href="excel/Alpivia_BvA_Pack.xlsm?raw=true"><img src="../images/button_excel.svg" height="36" alt="Download workbook (Excel)"></a>
<a href="../README.md"><img src="../images/button_all_projects.svg" height="36" alt="All projects"></a>

Alpivia is a made-up IT company in Milan that does consulting, managed services and software. For 2025 it planned EBITDA of EUR 2.77m and ended the year at EUR 2.05m. In this project I explain the difference of EUR 716k. I also show how a monthly report can be prepared with one click, and released only after it has been checked.

The one-pager is the short version. The brochure (5 pages) and the presentation (23 slides) give the details.

## From manual steps to one click

| Step | By hand | In the workbook |
|---|---|---|
| Load the exports | Paste each file and put the columns in order | The exports stay as they are, and the columns are read by name |
| Clean the codes | Correct each cost centre code | One formula gives all the codes the same format |
| Find the copies | Compare the files by eye | Repeated rows are marked and left out |
| Choose the month | Change the formulas on each sheet | One cell on the `Control` sheet |
| Check the totals | Compare them one by one | Nine checks on one sheet |
| Release the report | Print it | 1 click: the macro saves the PDF only if all nine checks pass, and writes a line in `Run_Log` |

The macro also counts the large differences that have no comment, or only a draft. The second column describes a typical manual process. It takes about four hours a month, and the workbook about 30 minutes. Both are my estimates, because I have not timed them yet.

## What the checks changed

I put four errors in the source files on purpose, to test the process. The March file was saved twice, EUR 69k of recruiting fees was on an account that was not on the list, the October file had its columns in another order, and some cost centre codes were written in different ways.

The first two matter most. If I leave both of them in, the report shows a gap of EUR 350k, about half of the real one.

Two figures in the checks come from outside the files:

- The approved revenue budget is typed from the minutes of the board, and is not copied from the budget file. So a wrong budget file cannot pass its own check.
- The control totals come from the accounting system, and not from the exports. So a missing file, or one loaded twice, shows at once.

## One figure, from the report to the invoices

The `Method` sheet follows one figure through the workbook: subcontractors in Consulting, September 2025.

| Question | Sheet | EUR |
|---|---|---|
| What did the ledger record? | `Ledger` | 139,090 |
| What do the single invoices say? | `Transactions` | 139,090 |
| What was the budget? | `Budget` | 73,231 |
| How much over budget? | `Facts` | 65,859 |

The same is true for all the balances: the 3,938 transactions add up to the ledger in every month, to the cent.

## Main findings

The first half of the year was in line with the plan. At the end of June EBITDA was EUR 14k above budget. In July the client Northwind paused some of its projects, and it ended the year EUR 674k below plan. Of that, EUR 606k is less work and EUR 67k is the weaker dollar. All the other clients together were EUR 201k above budget.

Most of the gap is in Consulting. It spent EUR 480k more than planned on subcontractors, and saved only EUR 109k in salaries by hiring late.

The gap comes from the last six months. If a full year goes like the second half, it would be about EUR 1.46m. This estimate also doubles costs that may not come back, such as recruiting fees. Before the 2026 budget is approved, I would ask Northwind to confirm how much work it plans to buy.

## Method

```mermaid
flowchart LR
    A[Ledger, budget, invoices, headcount, ECB rates] --> B[Clean and map]
    B --> C[Actual next to budget]
    C --> D[Report, KPIs, charts]
    D --> E[Nine checks]
    E --> F[Conclusions]
```

I place the actual results next to the budget, by month, account and cost centre. I convert invoices in other currencies into euro twice, at the monthly ECB rate [1] and at the budget rate. The difference is the effect of exchange rates, so it is not confused with lower sales.

## Screenshots

![Report sheet in Excel](reports/pictures/excel_report.png)

![Ledger sheet](reports/pictures/ledger_sheet.png)

## Contents

- `excel`: the workbook. Everything is in one file: the data, the calculations, the report, the charts and the conclusions. Start from the `Start` sheet, and read `Method` for the eight steps
- `reports`: the one-pager, the brochure and the presentation, each in PDF and in an editable version, with pictures of the workbook and of the Power BI pages
- `powerbi`: the report (`Alpivia.pbip`) and its formulas
- `data`: the source files, as they were exported. The workbook already contains them and does not read them from the folder
- `tests`: expected results, the list of tests and three Python scripts

The workbook uses only formulas and has no links to other files, so you can open it from any folder. The macro that saves the monthly PDF is inside it, with two buttons on the `Control` sheet. The `Macro` sheet explains each step. You do not have to use it.

## How to run the tests

```
pip install -r requirements.txt
python tests/check_transactions.py
python tests/recalculate_results.py
```

The first script checks that the transactions add up to the ledger. The second one calculates the results again from the source files, and writes them to `tests/Expected_Results.xlsx`, over the old file. `tests/generate_data.py` made the source files, and you do not need to run it.

## Power BI report

![Summary page](reports/pictures/power_bi_1_summary.png)

![Formula from budget to actual](reports/pictures/power_bi_formula.png)

The report has four pages: summary, from budget to actual, clients, costs. It reads the Excel workbook, so both show the same figures. You choose the month with the filter at the top of each page.

To open it, you need Power BI Desktop on Windows:

1. Open `powerbi/Alpivia.pbip`.
2. Go to Transform data, Edit parameters, and type the full path of `Alpivia_BvA_Pack.xlsm` on your computer.
3. Click Apply changes, or Refresh.

## Limitations

The Power BI report was tested in Power BI Desktop on 27 December 2026. The workbook and its macro were tested in Excel on the same day, and the macro again on 28 December, after the last changes. A second calculation in Python gives the same figures. All 15 tests in the [checklist](tests/UAT_checklist.md) pass.

The company and its figures are made up. I also put the business problems (Northwind, the subcontractors, the dollar) in the data on purpose, to test whether the analysis finds them. The exchange rates are real monthly averages for 2025 from the European Central Bank. The 2024 results of the companies I compare it with (Reply, Sesa, WIIT, Capgemini and Accenture) are real too, and their sources are in the `Peers` sheet.

## References

1. European Central Bank. Exchange Rates (EXR): monthly averages for the US dollar, pound sterling and Swiss franc against the euro, 2025. [ECB Data Portal](https://data.ecb.europa.eu/data/datasets/EXR)
2. Reply S.p.A. (2025, 13 March). [The Board of Directors approved the draft financial statements for the year 2024](https://www.reply.com/en/newsroom/financial-news/the-board-of-directors-approved-the-draft-financial-statements-for-the-year-2024). Used for the comparison in the brochure and the presentation.

© 2026 Soumyakanta Bera, [github.com/soumyakantabera](https://github.com/soumyakantabera), [MIT License](https://github.com/soumyakantabera/myprojects/blob/main/LICENSE).
