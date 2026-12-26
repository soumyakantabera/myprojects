# User stories (10)

Format: As a [role], I want [capability], so that [benefit]. Acceptance criteria are tested by the UAT cases in uat_results.md.

| ID | User story | Acceptance test | Where it lives | Priority |
|---|---|---|---|---|
| US-01 | As a controller, I want monthly revenue budget vs actual by month and channel, so that I see where we miss budget early. | UAT-05 | PnL_BvA | Must |
| US-02 | As a FP&A analyst, I want a price-volume-mix bridge by product family, so that I can explain the revenue gap in one chart. | UAT-06 | PVM_Bridge | Must |
| US-03 | As a cost controller, I want production variances split into material price, usage, labour rate, efficiency and overhead, so that I know which lever to act on. | UAT-07 | Cost_Variances | Must |
| US-04 | As a CFO, I want the 12 KPIs on one page with budget and last year, so that I can run the monthly review in 10 minutes. | UAT-04 | KPIs | Must |
| US-05 | As a data owner, I want duplicate lines and mixed date formats fixed automatically and logged, so that nobody fixes the same export by hand again. | UAT-01, UAT-02 | etl_dq_log | Must |
| US-06 | As a sales operations manager, I want lines with a missing SKU quarantined and listed, so that we correct them at source instead of losing revenue. | UAT-03 | quarantine_sales | Should |
| US-07 | As a finance manager, I want the warehouse to reconcile to the source extracts, so that I can trust every report. | UAT-04 | etl_run_log | Must |
| US-08 | As a supply chain manager, I want safety stock, reorder point and an action flag for the top 10 SKUs, plus a slow-mover list, so that I reorder on time and stop building stock nobody buys. | UAT-08 | Inventory | Should |
| US-09 | As a credit analyst, I want receivables ageing and DSO every month end, so that I chase the right customers first. | UAT-09 | v_kpi_monthly, fact_ar_ageing | Should |
| US-10 | As a treasurer, I want a 12-month cash calendar with Italian payment dates that flags months below the buffer, so that I arrange a credit line before December, not during it. | UAT-10 | Cash_Calendar | Should |

Example acceptance criteria (US-08): GIVEN a SKU with average monthly demand d, monthly demand standard deviation s and lead time L months, WHEN the pack is refreshed, THEN safety stock = 1.65 x s x SQRT(L), reorder point = d x L + safety stock, and the action says "Reorder now" if stock is below the reorder point.
