"""Works out the Power BI formulas a second time in pandas and compares them with powerbi/DAX_measures.txt and the warehouse.
This checks the logic of the formulas. It is not a test in Power BI.  Run:  python tests/check_dax.py
"""
import re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
load = lambda name: pd.read_csv(ROOT / "data" / "export" / f"{name}.csv")
month, sales, budget, prod, stock, opex, kpi = (load(n) for n in ("dim_month", "fact_sales", "fact_budget", "fact_production", "fact_inventory", "fact_opex", "v_kpi_monthly"))
prod["variance"] = prod[["mat_price_var", "mat_usage_var", "lab_rate_var", "lab_eff_var", "oh_eff_var"]].sum(axis=1)
total = lambda table, col, months: table.loc[table.month.isin(months), col].sum()

def measures(sel):
    """The measures for the months selected in dim_month."""
    d = month[sel(month)]; months = list(d.month); actual = list(d[d.is_actual == 1].month)
    both = [x for x in actual if x in set(budget.month)]                     # months with sales and budget
    ebitda = lambda ms: total(sales, "revenue", ms) - total(sales, "std_cogs", ms) - total(prod, "variance", ms) - total(opex, "actual", ms)
    budget_ebitda = lambda ms: total(budget, "revenue", ms) - total(budget, "std_cogs", ms) - total(opex, "budget", ms)
    last_year = {x: f"{int(x[:4]) - 1}{x[4:]}" for x in actual if f"{int(x[:4]) - 1}{x[4:]}" in set(sales.month)}
    with_stock = [x for x in months if x in set(stock.month)]
    revenue, budget_revenue, ly = total(sales, "revenue", months), total(budget, "revenue", both), total(sales, "revenue", list(last_year.values()))
    return {"Revenue": revenue, "Budget Revenue": budget_revenue, "Revenue vs Budget": total(sales, "revenue", both) - budget_revenue,
            "Gross Margin %": 100 * (revenue - total(sales, "std_cogs", months) - total(prod, "variance", months)) / revenue if revenue else None,
            "EBITDA": ebitda(months), "EBITDA vs Budget": ebitda(both) - budget_ebitda(both),
            "Inventory Value": total(stock, "closing_value", with_stock[-1:]), "Revenue LY": ly,
            "Revenue vs LY %": 100 * (total(sales, "revenue", list(last_year)) / ly - 1) if ly else None}

def main():
    everything, y2026 = measures(lambda d: d.year > 0), measures(lambda d: d.year == 2026)
    dax = (ROOT / "powerbi" / "DAX_measures.txt").read_text(encoding="utf-8"); bad = []
    first, second = dax.split("Expected values with no filter:")[1].split("With year 2026 selected:")
    second = second.split("\n")[0]
    for got, text, names in ((everything, first, ("Revenue", "Budget Revenue", "Revenue vs Budget", "Inventory Value", "Revenue LY", "Revenue vs LY %")),
                             (y2026, second, ("Revenue", "Gross Margin %", "EBITDA", "EBITDA vs Budget"))):
        for name in names:
            written = float(re.search(rf"(?:^|[|/]) *{re.escape(name)} (-?[\d,.]*\d)", text, re.M).group(1).replace(",", ""))
            if abs(written - got[name]) > (0.051 if "%" in name else 0.006): bad.append(f"{name}: file says {written}, calculated {got[name]:.2f}")
    for m, r in kpi.set_index("month").iterrows():                           # one month at a time, against the warehouse view
        got = measures(lambda d: d.month == m)
        pairs = [("Revenue", r.revenue), ("Inventory Value", r.inventory_value), ("Gross Margin %", r.gross_margin_pct)]
        if m >= "2026": pairs.append(("Revenue vs LY %", r.revenue_yoy_pct))
        bad += [f"{m} {n}: warehouse {v}, calculated {got[n]:.2f}" for n, v in pairs if abs(got[n] - v) > (0.051 if "%" in n else 0.011)]
    code = "\n".join(l.split("//")[0] for l in dax.splitlines())
    if "LASTDATE" in code: bad.append("LASTDATE returns 31 December 2026, where the stock is blank")
    return bad

if __name__ == "__main__":
    problems = main()
    print("\n".join(problems) or "Power BI formulas: all values agree")
    sys.exit(1 if problems else 0)
