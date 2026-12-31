<h1><picture><source media="(max-width: 640px)" srcset="../images/banner_navaro_mobile.svg"><img src="../images/banner_navaro.svg" width="100%" alt="Navaro Casa: 2026 budget and results to September. Python/SQL pipeline on 3 exports and 20,370 sales lines: Excel workbook, 12-month cash forecast, 12 tests. Monthly report by hand: 3 hours. With this project: 12 seconds. 1 command, before the review. The 3 hours are an estimate."></picture></h1>

<a href="reports/Navaro_One_Pager.pdf"><img src="../images/button_one_pager.svg" height="36" alt="View one-pager (PDF)"></a>
<a href="reports/Navaro_One_Pager_IT.pdf"><img src="../images/button_one_pager_it.svg" height="36" alt="View one-pager in Italian (PDF)"></a>
<a href="reports/Navaro_Brochure.pdf"><img src="../images/button_brochure.svg" height="36" alt="View brochure (PDF)"></a>
<a href="reports/Navaro_Deck.pdf"><img src="../images/button_presentation.svg" height="36" alt="View presentation (PDF)"></a>
<a href="excel/navaro_fpa_pack.xlsx?raw=true"><img src="../images/button_excel.svg" height="36" alt="Download workbook (Excel)"></a>
<a href="../README.md"><img src="../images/button_all_projects.svg" height="36" alt="All projects"></a>

Navaro Casa is a made-up company in Milan. It makes detergents and personal care products, buys in some accessories, and sells to supermarkets, wholesalers and online shops. From January to September 2026 it made EBITDA of EUR 3.15m, against a budget of EUR 4.44m. This EBITDA is approximate, because production overheads are counted at standard cost.

In this project I explain the difference of EUR 1.29m, and check whether there is enough cash for December. One command prepares everything, from the source files to the Excel workbook and its tests.

The one-pager is the short version. The brochure (5 pages) and the presentation (23 slides) give the details.

## One command for the month-end report

Every month, someone exports sales, operations and budget, corrects them in Excel and prepares the report. This takes about three hours (an estimate), and some errors still get through. The [requirements](reports/docs/requirements.md) describe the process today and the new one.

| Step | By hand | In the project |
|---|---|---|
| Clean the files | Correct dates, commas and customer codes in Excel | `python run_all.py` does it, and writes every correction in a log |
| Find the duplicates | Look for identical lines | Clean first, then compare invoice number and product |
| Lines without a product code | Delete or guess | Set aside in a list for the sales team, and not deleted |
| Agree the totals | Compare them one by one | The source file equals the clean data plus the rows taken out, to the cent |
| Check the documents | Read each figure again | A script compares them with the data |

The command takes about 12 seconds. It creates the data, the database, the workbook, the process maps and the documents in `reports/docs`, and runs 12 acceptance tests. Each test is linked to a written requirement.

## The documents are tested too

`src/check_project.py` builds the whole project again in temporary folders, with different time zones, languages and folder names. The results must always be the same. It then opens the one-pagers, the brochure, the presentation and this page, and compares their euro amounts and percentages with the data. It stops at a figure that is not in the results. It does not check that each sentence uses the right figure, so a person still has to read the text.

## Discounts, duplicates and open points

**Discounts.** The usual analysis of price, volume and mix by product family shows that lower prices cost EUR 403k. By product and sales channel, the discounts to supermarkets alone cost EUR 598k. The growth of online shops, where prices are higher, was hiding part of the cost.

**Duplicates.** There are 101 duplicated lines, worth EUR 290k. Only 53 are exact copies. The other 48 look like different lines until the data is clean.

**Closing list.** The workbook has a calendar for the month-end closing and ten controls, each with a person who prepares and a person who reviews. Three controls are still open: 41 lines to correct at the source, a possible write-down of the slow products, and the invoices that are more than 60 days late.

## Main findings

Every month closed below budget, and from July the gap grew faster. In that month the price of surfactant, the main raw material, rose by 14%. That cost EUR 309k in three months.

Supermarkets received an average discount of 26.6%, and the budget had 24%. This is the largest single cause of the gap.

Three products out of 30 make up 72% of the missing revenue. The company kept making and buying them as before, so in a year their stock went from EUR 198k to EUR 761k. If sales stay at this level, it takes about 23 months to sell it.

In my cash forecast, December ends at EUR 533k, and the minimum is EUR 1.00m. The extra month of salary, the VAT advance and a loan repayment all come in that month. In January cash is above the minimum again.

## Method

```mermaid
flowchart LR
    A[Sales, operations, budget] --> B[Python: read and clean]
    B --> Q[Lines set aside]
    B --> C[(SQLite)]
    C --> D[SQL: margins, variances, stock]
    D --> E[Excel workbook and checks]
    D --> F[Power BI report]
```

The cash forecast uses Italian payment dates, including the extra month of salary in December [2] and the VAT advance [1].

The sales file has 20,370 lines. I put errors in it on purpose, the kind found in Italian exports: two date formats, decimal commas, customer codes written in different ways, lines exported twice and lines without a product code. The business problems (discounts, slow products, the raw material) are on purpose too, to test whether the analysis finds them.

I set aside the 41 lines without a product code, worth EUR 117k, so they are not in the figures. Of these, EUR 43k belongs to 2026, so the real gap in revenue is a little smaller.

## Process maps

The two maps follow an order from the customer to the payment, with the Italian e-invoicing system (SDI). In the proposed process, credit is checked before the goods leave, and rejected invoices are corrected within five days.

![Process today](reports/docs/o2c_as_is.png)

![Proposed process](reports/docs/o2c_to_be.png)

## How to run the project

```
pip install -r requirements.txt
python run_all.py
```

It needs [LibreOffice](https://www.libreoffice.org/) to calculate the workbook. Without it, the script stops and explains how to continue with Excel.

```
python src/check_project.py
```

This is the check of the whole project described above. To repeat it more times, add for example `--runs 100`.

## Power BI report

![Summary page](reports/pictures/power_bi_1_summary.png)

The report has five pages: summary, sales, production and margin, stock and customers, data quality. The images in `reports/pictures` are screenshots from Power BI Desktop.

![Formula for the months of stock](reports/pictures/power_bi_formula.png)

To open it, you need Power BI Desktop on Windows:

1. Download this folder and place it at `C:\Navaro`, because the report reads the tables from `C:\Navaro\data\export`.
2. Open `powerbi\Navaro.pbip`. If an older version of Power BI does not open it, switch on "Power BI Project (.pbip)" in the preview features first.
3. Select Refresh to load the data.

For a different folder, change the parameter `DataFolder` under Transform data, Edit parameters. To get a single file, save the report as `.pbix`.

## Screenshots

![Checks sheet in Excel](reports/pictures/checks_sheet.png)

![Python run](reports/pictures/python_run.png)

## Contents

- `excel`: one workbook with the P&L, price and volume effects, production costs, stock, cash forecast, KPIs, charts, checks and a month-end closing list
- `reports`: the one-pager, the brochure and the presentation, each in PDF and in an editable version, pictures, and in `docs` the requirements, user stories, KPI definitions, test results and process maps
- `src`: the Python steps, the KPI queries in SQL and the tests
- `data`: source files and cleaned tables
- `powerbi`: the report (`Navaro.pbip`) and its formulas

## Limitations

The workbook was tested in Excel on 27 December 2026, and its nine checks say OK. On 29 December its default font was changed, with the same values and formulas. The Power BI report was tested in Power BI Desktop on the same day, and the Word and PowerPoint files were opened on Windows. Their texts were changed on 28 December, and the new versions were opened in the online version of Microsoft Office. The Power BI formulas also give the same results in Python. The product filter on the Sales page was tested with Laundry only. The Python scripts were run on Windows too, with Excel instead of LibreOffice, and gave the same figures.

EBITDA is approximate, because production overheads are counted at standard cost. All the extra production cost goes into the profit of this year, but stock grew by EUR 1.06m, so part of that cost could belong in stock. Salaries follow the commerce contract, with 14 monthly payments [2]. The contract of the chemical industry has 13, so July would change, but December would not. The cash forecast depends on my assumptions about payment times, purchases and tax, all listed in the workbook. The run time was measured on a Linux computer on 28 December 2026.

The company and all its figures are made up.

## References

1. Guarasci, G. (2025, 27 December). [Calcolo e scadenza dell'acconto IVA 2025](https://www.informazionefiscale.it/Calcolo-acconto-IVA-metodo-storico). Informazione Fiscale, with reference to Agenzia delle Entrate, Resolution 157/E of 23 December 2004.
2. Confcommercio. [CCNL Commercio: Contratto Collettivo Nazionale di Lavoro](https://www.confcommercio.it/approfondimenti/contratto-nazionale-commercio-terziario) (Terziario, Distribuzione e Servizi).

© 2026 Soumyakanta Bera, [github.com/soumyakantabera](https://github.com/soumyakantabera), [MIT License](https://github.com/soumyakantabera/myprojects/blob/main/LICENSE).
