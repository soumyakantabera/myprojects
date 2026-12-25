# Alpivia: 2025 budget and actual results

Alpivia is a made-up IT company based in Milan, with three lines of business: consulting, managed services and software. The budget for 2025 expected EBITDA of EUR 2.77m, and the company closed the year at EUR 2.05m. This project explains where the difference of EUR 716k comes from.

The [one-pager](one_pager/Alpivia_One_Pager.pdf) gives a summary, the [brochure](brochure/Alpivia_Brochure.pdf) explains the results in three pages, and the [presentation](deck/Alpivia_Deck.pdf) covers them in more detail in 13 slides.

## Main findings

The first half of the year was in line with the budget, and at the end of June the company was EUR 14k ahead. In July the client Northwind paused some of its projects, and it ended the year EUR 674k below plan. All other revenue together was EUR 201k above budget.

The shortfall is concentrated in Consulting, which spent EUR 480k more than planned on subcontractors and saved only EUR 109k in salaries from late hiring.

The 2025 result includes only six weak months. If the pace of the second half continued for a full year, the shortfall would be about EUR 1.46m. For this reason, the volume of work expected from Northwind should be agreed before the 2026 budget is approved.

## Data quality

The source files contain errors that I included on purpose, to test the process. The March file was saved twice, EUR 69k of recruiting fees was recorded on an account that was not mapped, the October file had its columns in a different order, and some cost centre codes were written in different ways.

The first two have the largest effect. If they had not been corrected, the shortfall would have appeared as EUR 350k, about half of the actual figure. The workbook now runs seven checks for problems of this kind, and the macro is written so that it does not save the PDF report if one of them fails.

## Contents

- `one_pager`, `brochure` and `deck`: the documents that present the results
- `output`: the September and December reports in PDF
- `excel`: the workbook, and `September_2025_Manual_Pack.xlsx`, which contains the same report for September made only with formulas
- `data`: ledger files, budget, billing, headcount and exchange rates
- `powerquery`, `vba`, `officescripts`: the code used in the workbook
- `powerbi`: formulas only, without a report
- `tests`: expected results and the list of tests

To refresh the workbook, this folder has to be placed at `C:\Alpivia`, because the queries read the files from there. The macro has to be imported from the `vba` folder first.

## Limitations

The refresh and the macro have not yet been run in desktop Excel, and the Power BI formulas have not been tested. The figures match a separate calculation made in Python, but this does not replace a test in Excel.

The company and its figures are made up. The exchange rates are real monthly averages for 2025 from the European Central Bank. The 2024 results of the companies used for comparison (Reply, Sesa, WIIT, Capgemini and Accenture) are also real, and their sources are listed in the `Benchmarks_Peers` sheet.
