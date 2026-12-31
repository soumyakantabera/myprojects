<h1><picture><source media="(max-width: 640px)" srcset="../images/banner_interpump_mobile.svg"><img src="../images/banner_interpump.svg" width="100%" alt="Interpump: Debt, forecast and value. Excel model on 3 years of accounts and 5 peers: 5-year forecast in 3 scenarios, DCF and multiples. New scenario by hand: 50 cells. With this model: 1 cell. Python checks 32 results in less than 1 second."></picture></h1>

<a href="reports/Interpump_One_Pager.pdf"><img src="../images/button_one_pager.svg" height="36" alt="View one-pager (PDF)"></a>
<a href="reports/Interpump_One_Pager_IT.pdf"><img src="../images/button_one_pager_it.svg" height="36" alt="View one-pager in Italian (PDF)"></a>
<a href="reports/Interpump_Brochure.pdf"><img src="../images/button_brochure.svg" height="36" alt="View brochure (PDF)"></a>
<a href="reports/Interpump_Deck.pdf"><img src="../images/button_presentation.svg" height="36" alt="View presentation (PDF)"></a>
<a href="excel/Interpump_Model.xlsx?raw=true"><img src="../images/button_excel.svg" height="36" alt="Download workbook (Excel)"></a>
<a href="../README.md"><img src="../images/button_all_projects.svg" height="36" alt="All projects"></a>

Interpump Group makes high-pressure pumps and hydraulic parts and is listed in Milan. Can it carry its debt, how does it compare with five peers, and what is a share worth?

The debt is easy to carry: 0.6 times EBITDA at the end of 2025, or 0.8 with the EUR 85.0m it has promised to pay for shares in subsidiaries. Interpump also has the highest margin of the six companies. My forecast gives EUR 31.0 per share, and the multiples of the peers give EUR 47 to 54. The price was EUR 41.54 on 23 December 2026.

The one-pager is the short version. The brochure (5 pages) and the presentation (19 slides) give the details.

## One model, calculated twice

| Task | By hand | In the model |
|---|---|---|
| Try another scenario | Type 50 assumptions again (ten drivers for five years) | Change one cell on the `Control` sheet |
| Check the typed accounts | Read each number again | Eleven totals for three years are compared with the printed reports |
| Review the formulas | Follow them one by one | Python calculates 32 results again from the typed numbers, in less than a second |
| Find a source | Search in the report | Every number on the `Data` sheet has its page |

The second column describes the usual manual work, and I have not measured it.

## Notes on the valuation

**The risk of Italy.** The Italian ten-year bond paid 4.5% in November 2026 [8]. Part of that is the risk of Italy, which is also in the risk premium [7]. I take it off the bond yield, so that it is not counted twice. The cost of capital goes from about 11.2% to 9.6%, and the value from EUR 25.8 to EUR 31.0 per share. Interpump used 9.12% in its own impairment test [1].

**Two values that do not agree.** My DCF values the company at 6.8 times EBITDA after 2030, and today it costs 10.4 times. To be worth the median multiple of the peers in 2030, 11.8 times, its cash would have to grow by 5.1% a year from then on. The model uses 2%, the inflation target of the ECB.

**Inventory and sales.** I also use the idea of my [thesis](../project-thesis-inventory-margins), in a simple form: inventory growth minus sales growth. For Interpump it was +7.8 points in 2024 and -2.7 in 2025, below the limit of 10 points. The thesis also compares each company with similar ones, and the model does not.

**Forecast and results.** The `Results_Check` sheet is ready for the 2026 results. My forecast is revenue of EUR 2,133m, EBITDA of EUR 471m and net debt of EUR 96m. When Interpump publishes its figures, they can be typed in and compared.

## Main figures

| EUR million | 2023 | 2024 | 2025 |
|---|---|---|---|
| Revenue | 2,240.0 | 2,078.4 | 2,070.7 |
| EBITDA | 536.7 | 456.6 | 462.0 |
| Net profit | 277.5 | 228.5 | 209.7 |
| Net debt | 486.5 | 409.0 | 291.1 |

Source: Interpump [1, 2].

| Company | EBITDA margin | Sales growth a year, 2023 to 2025 | EV/EBITDA |
|---|---|---|---|
| Interpump | 22.3% | -3.9% | 10.4 |
| Alfa Laval | 20.5% | +4.7% | 16.8 |
| Aalberts | 17.1% | -3.6% | 10.3 |
| Sulzer | 15.6% | +4.1% | 11.8 |
| GEA | 15.6% | +1.1% | 13.3 |
| Bucher | 12.8% | -9.7% | 7.7 |

Reported EBITDA, with one-off items included [5]. Prices of 23 December 2026 [6].

| Scenario | EBITDA 2030, EUR million | Value per share, EUR |
|---|---|---|
| Upside | 591 | 32.2 |
| Base | 553 | 31.0 |
| Downside | 445 | 25.6 |

## Method

```mermaid
flowchart LR
    A[Annual reports] --> B[Excel: Data]
    P[Prices, ECB, Damodaran] --> B
    B --> C[Eleven totals against the report]
    C --> D[Accounts and peers]
    D --> E[Forecast, three scenarios]
    E --> F[Value per share]
    F --> G[Python: second calculation]
```

The addresses of all the documents are on the `Sources` sheet.

**Valuation date.** The last accounts are those of 2025, so the model values the company at the end of 2025. It then moves the value to 23 December 2026 at the cost of equity, because the price is of that day. The cash of 2026 stays inside this value. The Python check also values the company from the end of 2026, with the forecast net debt of that date. That gives EUR 30.6, and the model gives EUR 30.7 after the 2026 dividend.

**Scenarios.** They leave out acquisitions, because the model has no cost for them. The upside grows one point more a year than the base. The company target of EUR 2.5bn in 2028 includes acquisitions [3].

**Beta.** I use the average of 210 European machinery companies [7], adjusted to the debt of Interpump.

## How to run it

```
pip install -r requirements.txt
python checks/check_model.py excel/Interpump_Model.xlsx
```

The script calculates 32 results a second time, and all of them agree. If you change something in the workbook, save it in Excel before you run the script.

## Screenshots

![Control sheet](reports/pictures/control_sheet.png)

![Checks sheet](reports/pictures/checks_sheet.png)

## Contents

- `excel`: the model, with the charts on their own sheet
- `reports`: the one-pager, the brochure and the presentation, each in PDF and in an editable version, with two pictures of the workbook
- `checks`: the Python check, the macro that runs it from Excel, and the Power Query code that loads its results into the `Checks` sheet

## Limitations

- The assumptions of the forecast are mine. The reason for each one is on the `Forecast` sheet.
- I left new acquisitions and share buybacks out of the forecast, so net debt falls faster than it really does. My forecast is EUR 96m at the end of 2026, and the company had EUR 276m in September 2026 [4].
- The number of shares is the one at the end of 2025, before the buybacks of 2026.
- I do not take the dividends paid in 2026 off the value per share, so it is a little too high.
- The workbook and the Power Query file were tested in Excel on 27 December 2026, and the workbook again on 28 December, after the last changes. The macro was tested from start to end on Windows: it finds Python, runs the check and refreshes the `Checks` sheet. All 32 results agree. If Python is missing, it stops with a message.
- The template of the workbook was generated with an AI assistant.

I made this project as an exercise. It is not investment advice.

## References

1. Interpump Group S.p.A. (2026). Annual Financial Report 2025. <https://interpumpgroup.it/sites/default/files/documents/ip_annual_report_2025_30_april_2026.pdf>
2. Interpump Group S.p.A. (2024). Annual Financial Report at 31 December 2023. <https://www.interpumpgroup.it/sites/default/files/documents/ip_annual_report_2023_15_april_2024.pdf>
3. Interpump Group S.p.A. (2026, 20 March). Approval of the 2025 consolidated financial statements, with the 2028 targets. <https://www.interpumpgroup.it/sites/default/files/documents/ip_2025_financial_results_20_march_2026.pdf>
4. Interpump Group S.p.A. (2026, 13 November). Third quarter 2026 results. <https://www.interpumpgroup.it/sites/default/files/documents/ip_2026_3q_presentation.pdf>
5. Annual reports 2025 of Bucher Industries, Alfa Laval, GEA Group, Aalberts and Sulzer. Addresses and pages are in the Sources sheet of the workbook.
6. Closing prices of 23 December 2026 from Borsa Italiana, SIX Swiss Exchange, Xetra and Euronext. Alfa Laval from Swedbank Aktiellt.
7. Damodaran, A. (2026, January). Country risk premiums, and betas by industry for Western Europe. NYU Stern. <https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html>
8. European Central Bank. Long-term interest rate for Italy, November 2026. <https://data.ecb.europa.eu/data/datasets/IRS>

© 2026 Soumyakanta Bera, [github.com/soumyakantabera](https://github.com/soumyakantabera), [MIT License](https://github.com/soumyakantabera/myprojects/blob/main/LICENSE).
