# Navaro Casa: 2026 budget and results to September

Navaro Casa is a made-up company in Milan. It makes detergents and personal care products, buys in some accessories, and sells to supermarkets, wholesalers and online shops. From January to September 2026 it made EBITDA of EUR 3.15m, and the budget was EUR 4.44m. This project finds out where the other EUR 1.29m went, and whether there is enough cash for December.

Start with the [one-pager](one_pager/Navaro_One_Pager.pdf), also [in Italian](one_pager/Navaro_One_Pager_IT.pdf). The [brochure](brochure/Navaro_Brochure.pdf) (5 pages) and the [presentation](deck/Navaro_Deck.pdf) (20 slides) go further.

## Main findings

Every month closed below budget, and the gap grew faster from July. In that month the price of surfactant, the main raw material, rose by 14%. It added EUR 309k of cost in three months.

Supermarkets got an average discount of 26.6%, while the budget planned 24%. This cost EUR 598k, more than any other single cause.

Three products out of 30 make up 72% of the missing revenue. The company went on making and buying them at the usual rate, so their stock grew from EUR 198k to EUR 761k in a year. At the current pace it would take about 23 months to sell.

In the cash forecast, December ends at EUR 533k against a minimum of EUR 1.00m. The extra month of salary, the VAT advance and a loan repayment all fall in that month. January is back above the minimum.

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

## Data quality

The sales file has 20,370 lines and contains deliberate errors, typical of Italian exports: two date formats, decimal commas, customer codes written in different ways, lines exported twice and lines without a product code.

The duplicates are the ones to watch. There are 101, worth EUR 290k, and only 53 are exact copies. The other 48 look like different lines until the data is clean, so the script cleans first and then compares invoice number and product.

The 41 lines without a product code, worth EUR 117k, are set aside and not included in the figures. Of these, EUR 43k belongs to 2026, so the real gap in revenue is slightly smaller.

## How to run the project

```
pip install -r requirements.txt
python run_all.py
```

It takes less than a minute and creates the data, the database, the workbook, the process maps and the documents in `docs`. It also runs 10 acceptance tests. It needs [LibreOffice](https://www.libreoffice.org/) to calculate the workbook. Without it, the script stops and explains how to continue with Excel.

```
python tests/audit_project.py
```

This one builds everything again in two temporary folders, compares the results, and checks the figures in the one-pagers, the brochure, the presentation and this page. To repeat it more times, add for example `--runs 100`.

## Power BI report

![Summary page](powerbi/preview/1_Summary.png)

The report has five pages: summary, sales, production and margin, stock and customers, data quality. The images in `powerbi/preview` were drawn with Python from the files of the report and are not screenshots of Power BI.

To open it, you need Power BI Desktop on Windows:

1. Download this folder and place it at `C:\Navaro`, because the report reads the tables from `C:\Navaro\data\export`.
2. Open `powerbi\Navaro.pbip`. If an older version of Power BI does not open it, switch on "Power BI Project (.pbip)" in the preview features first.
3. Select Refresh to load the data.

For a different folder, change the parameter `DataFolder` under Transform data, Edit parameters. To get a single file, save the report as `.pbix`.

## Screenshots

![Checks sheet in Excel](screenshots/1_excel_checks.png)

![Python run](screenshots/4_python_run.png)

All of them are in [screenshots](screenshots/README.md).

## Contents

- `one_pager`, `brochure` and `deck`: the documents that present the results
- `excel`: `Navaro_Charts.xlsx` has the charts used in the documents. The main workbook has the P&L, price and volume effects, production costs, stock, cash forecast, KPIs, checks and a month-end closing list
- `screenshots`: pictures of the workbook and the code, still to be added
- `src`: the Python steps
- `sql`: the KPI queries
- `docs`: requirements, user stories, KPI definitions, test results and two maps of the process from order to payment
- `tests`: the acceptance tests, the audit and a check of the Power BI files
- `data`: source files and cleaned tables
- `powerbi`: the report (`Navaro.pbip`), its formulas and a preview of the pages

## Limitations

The workbook was calculated in LibreOffice and has not yet been tested in desktop Excel. The Power BI report has not yet been opened in Power BI Desktop. Its formulas give the right results when they are worked out again in Python, and its files pass the checks of the Microsoft report tool, but that is not the same as a test in Power BI. The list of what is left to check is in [TODO.md](TODO.md).

EBITDA is approximate, because production overheads are counted at standard cost. The cash forecast depends on assumptions about payment times, purchases and tax, all listed in the workbook. The three hours a month mentioned in the process map are an estimate and have not been measured.

The company and all its figures are made up.

## References

1. Guarasci, G. (2025, 27 December). [Calcolo e scadenza dell'acconto IVA 2025](https://www.informazionefiscale.it/Calcolo-acconto-IVA-metodo-storico). Informazione Fiscale, with reference to Agenzia delle Entrate, Resolution 157/E of 23 December 2004.
2. Confcommercio. [CCNL Commercio: Contratto Collettivo Nazionale di Lavoro](https://www.confcommercio.it/approfondimenti/contratto-nazionale-commercio-terziario) (Terziario, Distribuzione e Servizi).
