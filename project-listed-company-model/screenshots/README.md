# Interpump: charts, screenshots and numbers to add

The pictures below are placeholders for now. To add a real one, save it here with the same file name, and it appears on this page.

**Never take a picture of `Data_Live`, `Data_Snapshot`, `Data` or `AR_Tieout`.** They show licensed FactSet data.

## Screenshots

| File | Where to take it |
|---|---|
| `1_control.png` | `P2_Interpump.xlsm`, sheet `Control` |
| `2_checks.png` | Same file, sheet `Checks`, columns B to E |
| `3_valuation.png` | Same file, sheet `Valuation`, rows 13 to 48 |
| `4_python_check.png` | The window after `python checks/p2_check.py excel/P2_Interpump.xlsm` |
| `5_power_query.png` | Data > Get Data > Launch Power Query Editor, then select `python_results` |
| `6_vba.png` | Alt+F11, then open the module `P2Macros` |

## Charts

Save the filled workbook in Excel, then run:

```
python checks/make_charts.py excel/P2_Interpump.xlsm
```

It draws the six charts in the `charts` folder. The names are the same as in the boxes of the documents.

## Numbers to add

In the documents they are marked "to add".

| Number | Where it is in the workbook |
|---|---|
| EBITDA margin of each peer | `Ratios_Peers`, J37 to J41 |
| EV/EBITDA of each peer and of Interpump | `Ratios_Peers`, G37 to G42 |
| Rank among the six companies | `Ratios_Peers`, J48 |
| EBITDA in 2030 (scenario chosen on `Control`) | `Forecast`, K64 |
| Cost of capital (WACC) | `Valuation`, C26 |
| Value per share from the DCF | `Valuation`, C45 |
| Share price | `Valuation`, C46 |
| Effect of the discount rate | `Sensitivity`, D8 to H12 |

## Control sheet

![Control sheet](1_control.png)

## Checks sheet

![Checks sheet](2_checks.png)

## Valuation sheet

![Valuation sheet](3_valuation.png)

## Python check

![Python check](4_python_check.png)

## Power Query editor

![Power Query editor](5_power_query.png)

## VBA editor

![VBA editor](6_vba.png)
