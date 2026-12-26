# Listed company model (draft)

An Excel model for one listed Italian company: financial statements, comparison with five peers, a five-year forecast and a valuation. **It is still an empty template.** No company has been chosen, so there are no results yet.

The plan is to load three years of data from FactSet, check them against the annual report, and finish with a two-page memo and six slides.

## What the model covers

- Italian reclassified statements (invested capital, net financial position, equity)
- Ratios against five peers
- Forecast for five years in three scenarios
- WACC, DCF and comparable companies
- Checks in Excel, plus a second calculation in Python

To see how it looks when filled in, open `example/TESTCO_filled_example.xlsx`. TESTCO is a made-up company.

## How to run the Python check

```
pip install -r requirements.txt
python checks/p2_check.py example/TESTCO_filled_example.xlsx
```

With the example, all 32 values agree.

## Contents

- `excel`: the empty model
- `example`: the same model filled in for TESTCO
- `vba`: macros to load the FactSet formulas, save a copy of the data and run the Python check
- `powerquery`: loads the Python results into the workbook
- `checks`: the Python check
- `docs`: outlines for the memo and the slides

The workbook expects to find the Python results in `C:\P2\p2-listed-company-model\checks`. For another folder, change the path in cell C41 of the `Control` sheet.

## Limitations

The macros, the Power Query file and the FactSet formulas have not been tested, because they need desktop Excel and a FactSet login. The template was generated with an AI assistant.

FactSet data is licensed, so a filled workbook will not be published here. This is a learning exercise and not investment advice.
