# Alpivia: 2025 budget and actual results

Alpivia is a made-up IT company based in Milan, with three lines of business: consulting, managed services and software. It budgeted EBITDA of EUR 2.77m for 2025 and ended the year at EUR 2.05m. This project finds out where the EUR 716k went.

Short on time? Read the [one-pager](one_pager/Alpivia_One_Pager.pdf). The [brochure](brochure/Alpivia_Brochure.pdf) (3 pages) and the [presentation](deck/Alpivia_Deck.pdf) (13 slides) go further.

## Main findings

The first half went to plan. At the end of June the company was even EUR 14k ahead. In July the client Northwind paused some of its projects, and it ended the year EUR 674k below plan. All other revenue together was EUR 201k above budget.

Consulting is where it hurts. It spent EUR 480k more than planned on subcontractors and saved only EUR 109k in salaries from late hiring.

The 2025 result includes only six weak months. If the pace of the second half continued for a full year, the shortfall would be about EUR 1.46m. So before anyone approves the 2026 budget, Northwind needs to say how much work it will buy.

## Data quality

The source files contain deliberate errors, to test the process. The March file was saved twice, EUR 69k of recruiting fees was recorded on an account that was not mapped, the October file had its columns in a different order, and some cost centre codes were written in different ways.

The first two matter most. Left uncorrected, they would shrink the shortfall to EUR 350k, about half of the real figure. The workbook now runs seven checks for problems of this kind, and the macro is written so that it does not save the PDF report if one of them fails.

## Contents

- `one_pager`, `brochure` and `deck`: the documents that present the results
- `output`: the September and December reports in PDF
- `excel`: the workbook, and `September_2025_Manual_Pack.xlsx`, which contains the same report for September made only with formulas
- `data`: ledger files, budget, billing, headcount and exchange rates. `GL_transactions_2025.csv` has the invoices, credit notes and payroll postings behind the ledger balances; the workbook does not use it yet
- `powerquery`, `vba`, `officescripts`: the code used in the workbook
- `powerbi`: formulas only, without a report
- `tests`: expected results, the list of tests, and `check_transactions.py`, which checks that the transactions add up to the ledger

To refresh the workbook, this folder has to be placed at `C:\Alpivia`, because the queries read the files from there. The macro has to be imported from the `vba` folder first.

## Limitations

The refresh and the macro have not yet been run in desktop Excel, and the Power BI formulas have not been tested. The figures match a separate calculation made in Python, but that is not the same as a test in Excel.

The company and its figures are made up. The exchange rates are real monthly averages for 2025 from the European Central Bank. The 2024 results of the companies used for comparison (Reply, Sesa, WIIT, Capgemini and Accenture) are also real, and their sources are listed in the `Benchmarks_Peers` sheet.
