# Listed company model (draft)

An Excel model for one listed Italian company: financial statements, comparison with five peers, a five-year forecast and a valuation. The company is Interpump Group, compared with Bucher, Alfa Laval, GEA, Aalberts and Sulzer. **The workbook is ready, but has no company data in it yet**, so there are no results.

The plan is to load three years of data from FactSet, check them against the annual report, and finish with a two-page memo and six slides.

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

## Contents

- `excel`: the Interpump workbook and the empty model for any company
- `example`: the same model filled in for TESTCO
- `vba`: macros to load the FactSet formulas, save a copy of the data and run the Python check
- `powerquery`: loads the Python results into the workbook
- `checks`: the Python check
- `docs`: outlines for the memo and the slides

The workbook finds the Python results by itself when it is saved in the `excel` folder. If it doesn't, type the path in cell C41 of the `Control` sheet.

## Valuation date

The DCF is worked out at the end of the last full fiscal year, then rolled forward to the valuation date at the cost of equity. Dividends paid in between are not deducted, so the value is slightly high.

## Limitations

The macros, the Power Query file and the FactSet formulas have not been tested, because they need desktop Excel and a FactSet login. The FactSet codes are likely codes, still to be confirmed. The template was generated with an AI assistant.

FactSet data is licensed, so a filled workbook will not be published here. This is a learning exercise and not investment advice.
