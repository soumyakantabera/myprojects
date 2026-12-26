# The 12 KPIs: number, name, business definition, formula, source, owner, frequency.
KPI_DEFS = [
 ("1", "Revenue", "Net invoiced sales after discounts and credit notes", "SUM(qty x net price)", "fact_sales", "FP&A", "Monthly"),
 ("2", "Revenue vs budget %", "How far actual revenue is from the FY2026 budget", "(actual - budget) / budget", "fact_sales, fact_budget", "FP&A", "Monthly"),
 ("3", "Volume", "Units sold, net of returns", "SUM(qty)", "fact_sales", "Sales", "Monthly"),
 ("4", "Average net price", "Revenue per unit sold", "revenue / volume", "fact_sales", "Sales", "Monthly"),
 ("5", "Gross margin %", "Margin after cost of goods sold at standard and production variances", "(revenue - std COGS - production variances) / revenue", "fact_sales, fact_production", "Controlling", "Monthly"),
 ("6", "Contribution % by channel", "What each channel earns before fixed costs", "(revenue - std COGS) / revenue, by channel", "v_margin_channel", "Controlling", "Monthly"),
 ("7", "Production cost variance", "Actual production cost minus standard cost of what was produced (positive = unfavourable)", "material price + usage + labour rate + efficiency + overhead efficiency", "fact_production", "Cost controller", "Monthly"),
 ("8", "Opex vs budget %", "Operating expenses against budget", "(actual opex - budget opex) / budget opex", "fact_opex", "FP&A", "Monthly"),
 ("9", "EBITDA margin % (approx.)", "Operating margin before depreciation; production overhead is absorbed at standard", "(gross margin - opex) / revenue", "all facts", "CFO", "Monthly"),
 ("10", "DSO", "Days of sales tied up in receivables", "open AR (gross) / last 3 months revenue x 1.22 x 91", "fact_ar_ageing, fact_sales", "Credit", "Monthly"),
 ("11", "Receivables over 60 days overdue %", "Share of open receivables more than 60 days past due date", "AR in 61-90 and 90+ buckets / open AR", "fact_ar_ageing", "Credit", "Monthly"),
 ("12", "DIO", "Days of cost of sales held as inventory", "inventory at standard / last 3 months std COGS x 91", "fact_inventory, fact_sales", "Supply chain", "Monthly"),
]
