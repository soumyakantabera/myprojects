# Listed company model (draft)

An Excel model for one listed Italian company: financial statements, comparison with five peers, a five-year forecast and a valuation. The company is Interpump Group, compared with Bucher, Alfa Laval, GEA, Aalberts and Sulzer. **The workbook is ready, but has no market data in it yet.** The documents show the published results for 2023 to 2025. The peers, the forecast and the value per share are still to be added.

Project question: can Interpump carry its debt, how does it compare with five peers, and what is a share worth?

Documents: [one-pager](one_pager/Interpump_One_Pager.pdf), [brochure](brochure/Interpump_Brochure.pdf), [presentation](deck/Interpump_Deck.pdf)

## Published results

| EUR million | 2023 | 2024 | 2025 |
|---|---|---|---|
| Revenue | 2,240.0 | 2,078.4 | 2,070.7 |
| EBITDA | 536.7 | 456.2 | 462.0 |
| Net profit | 277.5 | 228.5 | 209.7 |
| Net debt | 486.5 | 409.0 | 291.1 |

Source: Interpump [1, 2]. In 2025 sales were flat and net debt fell to 0.6 times EBITDA.

## Method

```mermaid
flowchart LR
    A[FactSet] --> B[Excel: load and save a copy]
    R[Annual report] --> C[Check eight lines]
    B --> C
    C --> D[Reclassified accounts and peers]
    D --> E[Forecast, three scenarios]
    E --> F[Value per share]
    F --> G[Python: second calculation]
```

## What the model covers

- Italian reclassified statements (invested capital, net financial position, equity)
- Ratios against five peers
- Forecast for five years in three scenarios
- WACC, DCF and comparable companies
- Checks in Excel, plus a second calculation in Python

To see how it looks when filled in, open `example/TESTCO_filled_example.xlsx`. TESTCO is a made-up company.

## How to load the data

1. Open `excel/P2_Interpump_START.xlsx` in desktop Excel with FactSet, and save it straight away as `excel/P2_Interpump.xlsm`. Git ignores that name, so licensed data stays private.
2. Press Refresh on the FactSet ribbon. The formulas are already in place. Column I of `FactSet_Codes` shows any code that returns nothing.
3. If the connection test in `FactSet_Codes` D49 shows `#NAME?`, import `vba/P2Macros.bas` and run `LoadFactSetFormulas`.
4. Run `TakeSnapshot`, then type the annual report figures on `AR_Tieout`.
5. Replace everything marked STARTER on `Control` and `Forecast`. Those are placeholders, not a view on the company.

## How to run the Python check

```
pip install -r requirements.txt
python checks/p2_check.py example/TESTCO_filled_example.xlsx
```

With the example, all 32 values agree.

To draw the charts, run `python checks/make_charts.py` with the filled workbook. It also works with the example.

## Screenshots

![Control sheet](screenshots/1_control.png)

All of them, with the list of what is still missing, are in [screenshots](screenshots/README.md).

## Contents

- `excel`: the Interpump workbook and the empty model for any company
- `example`: the same model filled in for TESTCO
- `vba`: macros to load the FactSet formulas, save a copy of the data and run the Python check
- `powerquery`: loads the Python results into the workbook
- `checks`: the Python check and the script that draws the charts
- `one_pager`, `brochure` and `deck`: the documents
- `screenshots`: pictures of the workbook and the code, still to be added

The workbook finds the Python results by itself when it is saved in the `excel` folder. If it doesn't, type the path in cell C41 of the `Control` sheet.

## Valuation date

The DCF is worked out at the end of the last full fiscal year, then rolled forward to the valuation date at the cost of equity. Dividends paid in between are not deducted, so the value is slightly high.

## Limitations

The macros, the Power Query file and the FactSet formulas have not been tested, because they need desktop Excel and a FactSet login. The FactSet codes are likely codes, still to be confirmed. The template was generated with an AI assistant.

FactSet data is licensed, so a filled workbook will not be published here. This is a learning exercise and not investment advice.

## References

1. Interpump Group S.p.A. (2026, 20 March). Approval of the 2025 consolidated financial statements. <https://www.emarketstorage.it/sites/default/files/comunicati/2026-03/20260320_179388.pdf>
2. Interpump Group S.p.A. (2024). Annual Financial Report at 31 December 2023. <https://www.interpumpgroup.it/sites/default/files/documents/ip_annual_report_2023_15_april_2024.pdf>
3. Damodaran, A. (2026, 5 January). Country default spreads and risk premiums. NYU Stern. <https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html>
4. European Central Bank. Long-term interest rate statistics for EU Member States. <https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/long_term_interest_rates/html/index.en.html>
5. Interpump Group S.p.A. (2026). Annual Financial Report 2025. <https://interpumpgroup.it/sites/default/files/documents/ip_annual_report_2025_30_april_2026.pdf>
