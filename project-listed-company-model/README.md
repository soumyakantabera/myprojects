# Interpump: debt, forecast and value

Interpump Group makes high-pressure pumps and hydraulic parts and is listed in Milan. Can it carry its debt, how does it compare with five peers, and what is a share worth?

The debt is easy to carry: 0.6 times EBITDA at the end of 2025. Interpump also has the highest margin of the six companies. The value per share is less clear. My forecast gives EUR 31.0, the multiples of the peers give EUR 47 to 54, and the price was EUR 41.54 on 23 December 2026.

Documents: [one-pager](one_pager/Interpump_One_Pager.pdf), [brochure](brochure/Interpump_Brochure.pdf), [presentation](deck/Interpump_Deck.pdf)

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
| Upside | 619 | 34.3 |
| Base | 553 | 31.0 |
| Downside | 445 | 25.6 |

## Method

```mermaid
flowchart LR
    A[Annual reports] --> B[Excel: Data]
    P[Prices, ECB, Damodaran] --> B
    B --> C[Eight totals against the report]
    C --> D[Accounts and peers]
    D --> E[Forecast, three scenarios]
    E --> F[Value per share]
    F --> G[Python: second calculation]
```

Every number on the `Data` sheet has the page it comes from. The addresses of all the documents are on the `Sources` sheet.

**Risk-free rate.** The Italian ten-year bond paid 4.5% in November 2026 [8]. Part of that is the risk of Italy, which is also in the risk premium [7]. Taking it off the bond yield avoids counting it twice. It lowers the cost of capital from about 11.2% to 9.6%. Interpump used 9.12% in its own impairment test [1].

**Beta.** The average of 210 European machinery companies [7], adjusted to the debt of Interpump.

## How to run it

```
pip install -r requirements.txt
python checks/p2_check.py excel/Interpump_Model.xlsx
python checks/make_charts.py
```

The first script works out 32 results a second time, and all of them agree. The second draws the charts. After a change in the workbook, save it in Excel before running them.

## Screenshots

![Control sheet](screenshots/1_control.png)

All of them are in [screenshots](screenshots/README.md).

## Contents

- `excel`: the model
- `one_pager`, `brochure` and `deck`: the documents
- `charts`: the charts used in the documents, drawn by `checks/make_charts.py`
- `screenshots`: pictures of the workbook and the code, still to be added
- `checks`: the Python check and the script for the charts
- `powerquery`: loads the Python results into the `Checks` sheet
- `vba`: a macro that runs the Python check from Excel

## Limitations

- The assumptions of the forecast are mine. The reason for each one is on the `Forecast` sheet.
- New acquisitions and share buybacks are not in the forecast, so its net debt falls faster than in reality.
- Dividends paid in 2026 are not taken off the value per share, so it is slightly high.
- The macro and the Power Query file have not been tested in desktop Excel yet.
- The template of the workbook was generated with an AI assistant.

This is a learning exercise and not investment advice.

## References

1. Interpump Group S.p.A. (2026). Annual Financial Report 2025. <https://interpumpgroup.it/sites/default/files/documents/ip_annual_report_2025_30_april_2026.pdf>
2. Interpump Group S.p.A. (2024). Annual Financial Report at 31 December 2023. <https://www.interpumpgroup.it/sites/default/files/documents/ip_annual_report_2023_15_april_2024.pdf>
3. Interpump Group S.p.A. (2026, 20 March). Approval of the 2025 consolidated financial statements, with the 2028 targets. <https://www.emarketstorage.it/sites/default/files/comunicati/2026-03/20260320_179388.pdf>
4. Interpump Group S.p.A. (2026, 13 November). Third quarter 2026 results. <https://www.interpumpgroup.it/sites/default/files/documents/ip_2026_3q_presentation.pdf>
5. Annual reports 2025 of Bucher Industries, Alfa Laval, GEA Group, Aalberts and Sulzer. Addresses and pages are in the Sources sheet of the workbook.
6. Closing prices of 23 December 2026 from Borsa Italiana, SIX Swiss Exchange, Xetra and Euronext. Alfa Laval from Swedbank Aktiellt.
7. Damodaran, A. (2026, January). Country risk premiums, and betas by industry for Western Europe. NYU Stern. <https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html>
8. European Central Bank. Long-term interest rate for Italy, November 2026. <https://data.ecb.europa.eu/data/datasets/IRS>
