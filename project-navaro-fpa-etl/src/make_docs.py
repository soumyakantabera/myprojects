"""Writes the files in docs from the results of the last run:  python src/make_docs.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kpi_list import KPI_DEFS
from figures import load

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "reports" / "docs"
F = load()
ch = F["channel"]


def eur(v):
    return f"EUR {v/1e6:,.2f}m" if abs(v) >= 1e6 else f"EUR {v/1e3:,.0f}k"


def gap(v):
    return ("+" if v > 0 else "") + f"{v/1e3:,.0f}k"


key = f"""# Key numbers

Made-up company, made-up data. This file is written by the last run (`src/make_docs.py`), and the reports are checked against it. Unless stated otherwise, the figures cover January to September 2026.

| Topic | Number |
|---|---|
| Revenue 2025, full year | {eur(F['revenue_2025'])} |
| Revenue | {eur(F['revenue'])} against a budget of {eur(F['revenue_budget'])}: {eur(F['revenue_gap'])} ({F['revenue_gap']/F['revenue_budget']:.1%}) |
| Gross margin | {F['gm_pct']:.1%} against {F['gm_pct_budget']:.1%} |
| EBITDA (approximate) | {eur(F['ebitda'])} against {eur(F['ebitda_budget'])}: {eur(F['ebitda_gap'])} |
| From budget to actual EBITDA, EUR | supermarket discounts {gap(F['discounts'])}, three slow products {gap(F['slow_margin'])}, other sales {gap(F['other_sales'])}, raw material price {gap(-F['material_price'])}, other production costs {gap(-F['other_production'])}, operating costs {gap(F['opex_saving'])} |
| Price, volume and mix by product family | volume {eur(F['pvm_volume'])}, mix {eur(F['pvm_mix'])}, price {eur(F['pvm_price'])} |
| Three slow products (P05, P16, T07) | revenue {eur(F['slow_gap'])} against budget, {F['slow_share']:.0%} of the whole gap |
| Supermarkets (GDO) | revenue {eur(ch.gap['GDO'])} against budget; average discount {ch.discount['GDO']:.1%} against {ch.discount_ly['GDO']:.1%} a year earlier |
| Online | revenue {ch.growth['E-commerce']:+.0%} on January to September 2025 and {eur(ch.gap['E-commerce'])} above budget |
| Contribution by channel | online {ch.contribution['E-commerce']:.1%}, supermarkets {ch.contribution['GDO']:.1%}, wholesalers {ch.contribution['Wholesaler']:.1%} |
| Production costs above standard | {eur(F['production'])}, of which raw material price {eur(F['material_price'])} |
| Raw material price since July | {F['material_rise']:.0%} above standard, {eur(F['material_q3'])} in three months |
| Stock | {F['dio']:.0f} days in September 2026, {F['dio_ly']:.0f} a year earlier; {eur(F['stock'])} against {eur(F['stock_ly'])} |
| Stock of the three slow products | {eur(F['slow_stock'])} against {eur(F['slow_stock_ly'])} a year earlier, about {F['slow_cover']:.0f} months of sales |
| Customers | unpaid invoices equal to {F["dso"]:.1f} days of sales (DSO), {F['dso_ly']:.1f} a year earlier; {F['overdue60']:.1f}% of open invoices more than 60 days late ({eur(F['overdue60_eur'])}) |
| Cash forecast | lowest point {eur(F['cash_low'])} in {F['cash_low_month']}, {eur(F['cash_short'])} under the {eur(F['cash_min'])} minimum |
| Duplicated invoice lines | {F['dup_rows']} removed, worth {eur(F['dup_value'])}; comparing whole rows would have found only {F['dup_exact']} |
| Lines without a product code | {F['quar_rows']} set aside, worth {eur(F['quar_value'])} ({eur(F['quar_value_2026'])} in 2026) |
| Reconciliation | source {eur(F['rec']['source_raw'])} = duplicates {eur(F['rec']['duplicates_removed'])} + set aside {eur(F['rec']['quarantined'])} + warehouse {eur(F['rec']['warehouse'])}; difference EUR {F['rec']['difference']:.2f} |
"""
(DOCS / "key_numbers.md").write_text(key, encoding="utf-8")

# KPI dictionary
kd = [
    "# KPI dictionary",
    "",
    "| # | KPI | Business definition | Formula | Source | Owner | Frequency |",
    "|---|---|---|---|---|---|---|",
]
kd += ["| " + " | ".join(d) + " |" for d in KPI_DEFS]
(DOCS / "kpi_dictionary.md").write_text("\n".join(kd) + "\n", encoding="utf-8")

# user stories
US = [
    (
        "US-01",
        "controller",
        "monthly revenue budget vs actual by month and channel",
        "I see where we miss budget early",
        "UAT-05",
        "PnL_BvA",
    ),
    (
        "US-02",
        "FP&A analyst",
        "a price-volume-mix bridge by product family",
        "I can explain the revenue gap in one chart",
        "UAT-06",
        "PVM_Bridge",
    ),
    (
        "US-03",
        "cost controller",
        "production variances split into material price, usage, labour rate, efficiency and overhead",
        "I know which cost to work on",
        "UAT-07",
        "Cost_Variances",
    ),
    (
        "US-04",
        "CFO",
        "the 12 KPIs on one page with budget and last year",
        "I can run the monthly review in 10 minutes",
        "UAT-11",
        "KPIs",
    ),
    (
        "US-05",
        "data owner",
        "duplicate lines and mixed date formats fixed automatically and logged",
        "nobody fixes the same export by hand again",
        "UAT-01, UAT-02",
        "etl_dq_log",
    ),
    (
        "US-06",
        "sales operations manager",
        "lines with a missing SKU quarantined and listed",
        "we correct them at source instead of losing revenue",
        "UAT-03, UAT-12",
        "quarantine_sales",
    ),
    (
        "US-07",
        "finance manager",
        "the warehouse to reconcile to the source extracts",
        "I can trust every report",
        "UAT-04",
        "etl_run_log",
    ),
    (
        "US-08",
        "supply chain manager",
        "safety stock, reorder point and an action flag for the top 10 SKUs, plus a slow-mover list",
        "I reorder on time and stop building stock nobody buys",
        "UAT-08",
        "Inventory",
    ),
    (
        "US-09",
        "credit analyst",
        "receivables ageing and DSO every month end",
        "I chase the right customers first",
        "UAT-09",
        "v_kpi_monthly, fact_ar_ageing",
    ),
    (
        "US-10",
        "treasurer",
        "a 12-month cash calendar with Italian payment dates that flags months below the buffer",
        "I can arrange a credit line before December",
        "UAT-10",
        "Cash_Calendar",
    ),
]
us = [
    "# User stories (10)",
    "",
    "Format: As a [role], I want [capability], so that [benefit]. Acceptance criteria are tested by the UAT cases in uat_results.md.",
    "",
    "| ID | User story | Acceptance test | Where it lives | Priority |",
    "|---|---|---|---|---|",
]
pri = {
    "US-01": "Must",
    "US-02": "Must",
    "US-03": "Must",
    "US-04": "Must",
    "US-05": "Must",
    "US-06": "Should",
    "US-07": "Must",
    "US-08": "Should",
    "US-09": "Should",
    "US-10": "Should",
}
us += [f"| {a} | As a {b}, I want {c}, so that {d}. | {e} | {f} | {pri[a]} |" for a, b, c, d, e, f in US]
us += [
    "",
    'Example acceptance criteria (US-08): GIVEN a SKU with average monthly demand d, monthly demand standard deviation s and lead time L months, WHEN the pack is refreshed, THEN safety stock = 1.65 x s x SQRT(L), reorder point = d x L + safety stock, and the action says "Reorder now" if stock is below the reorder point.',
]
(DOCS / "user_stories.md").write_text("\n".join(us) + "\n", encoding="utf-8")

# requirements
rq = """# Requirements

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
"""
(DOCS / "requirements.md").write_text(rq, encoding="utf-8")

print("docs written:", ", ".join(sorted(p.name for p in DOCS.glob("*.md"))))
