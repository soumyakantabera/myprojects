# Requirements

Navaro Casa is a made-up company in Milan that makes and sells detergents and personal care products. Its plant is in Lodi, and it sells to supermarkets (GDO), wholesalers and online shops. All the data is made up.

## 1. Problem
Every month the controller exports three files (sales, operations and budget), corrects them by hand in Excel and prepares the report. It takes an estimated three hours. Some errors get through: invoice lines exported twice, dates in two formats, decimal commas and missing product codes. Nobody checks the credit limit before goods are shipped, and invoices rejected by SDI, the Italian e-invoicing system, are noticed days later.

![Today](o2c_as_is.png)

## 2. Goal
One command cleans and loads the data, then prepares the Excel pack, the 12 KPIs, the stock analysis and the cash calendar. Every correction is written to a log, lines that cannot be used are set aside in a list, and the totals have to agree with the source files.

![Proposed](o2c_to_be.png)

## 3. Stakeholders
| Stakeholder | Needs | Output |
|---|---|---|
| CFO | KPIs, margin, cash, a short monthly review | KPIs sheet, one-pager |
| Controller | Reliable totals and a clear budget gap | PnL_BvA, PVM_Bridge, Checks |
| Cost controller | Why production cost moved | Cost_Variances |
| Supply chain manager | What to reorder and what not to make | Inventory |
| Credit analyst | Who to chase | AR ageing, DSO |
| Treasurer | Cash dips before they happen | Cash_Calendar |
| Sales operations / data owner | Clean master data | etl_dq_log, quarantine_sales |

## 4. Functional requirements
| Req | Requirement | Story | Built in | Test |
|---|---|---|---|---|
| FR-01 | Remove duplicate lines by invoice number + SKU after standardising | US-05 | src/etl.py | UAT-01 |
| FR-02 | Parse ISO and dd/mm/yyyy dates, decimal commas, messy customer codes | US-05 | src/etl.py | UAT-02 |
| FR-03 | Quarantine lines with a missing or unknown SKU, or an unknown customer, never drop them | US-06 | src/etl.py, quarantine_sales | UAT-03, UAT-12 |
| FR-04 | Reconcile source = duplicates + quarantine + warehouse within EUR 1 | US-07 | src/etl.py | UAT-04 |
| FR-05 | Unpivot the wide budget to SKU x channel x month | US-01 | src/etl.py | UAT-05 |
| FR-06 | Price-volume-mix bridge by family that sums to the revenue change | US-02 | src/kpi.sql, PVM_Bridge | UAT-06 |
| FR-07 | Standard cost variances by SKU that equal the warehouse total | US-03 | src/etl.py, Cost_Variances | UAT-07 |
| FR-08 | Inventory roll-forward, ABC, safety stock, reorder point, slow movers | US-08 | src/etl.py, Inventory | UAT-08 |
| FR-09 | Receivables open at each month end, ageing buckets, DSO | US-09 | src/etl.py, src/kpi.sql | UAT-09 |
| FR-10 | 12-month cash calendar with Italian dates and a buffer flag | US-10 | Cash_Calendar | UAT-10 |
| FR-11 | 12 KPIs with one definition each | US-04 | src/kpi.sql, KPI_Dictionary | UAT-11 |

## 5. Non-functional requirements
Full refresh in under 1 minute (it takes a few seconds). The same input always gives the same output. Formulas visible in Excel; inputs in blue. No personal data: customers are made-up codes.

## 6. Expected benefit
The three hours of manual work a month are an estimate and have not been measured. The pack also shows some problems earlier, such as the July price rise, the stock that does not sell and the lack of cash in December.
