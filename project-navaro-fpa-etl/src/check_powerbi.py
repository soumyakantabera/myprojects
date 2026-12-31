"""Works out the main Power BI formulas a second time in pandas and compares them with powerbi/DAX_measures.txt and the warehouse.
Then checks that every table, column and formula used in powerbi/Navaro.pbip exists.
It is not a test in Power BI.  Run:  python src/check_powerbi.py
"""

import json
import re
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return pd.read_csv(ROOT / "data" / "export" / f"{name}.csv")


month, sales, budget, prod, stock, opex, kpi = (
    load(n)
    for n in (
        "dim_month",
        "fact_sales",
        "fact_budget",
        "fact_production",
        "fact_inventory",
        "fact_opex",
        "v_kpi_monthly",
    )
)
prod["variance"] = prod[["mat_price_var", "mat_usage_var", "lab_rate_var", "lab_eff_var", "oh_eff_var"]].sum(
    axis=1
)


def total(table, col, months):
    return table.loc[table.month.isin(months), col].sum()


def measures(sel):
    """The measures for the months selected in dim_month."""
    d = month[sel(month)]
    months = list(d.month)
    actual = list(d[d.is_actual == 1].month)
    both = [x for x in actual if x in set(budget.month)]  # months with sales and budget

    def ebitda(ms):
        return (
            total(sales, "revenue", ms)
            - total(sales, "std_cogs", ms)
            - total(prod, "variance", ms)
            - total(opex, "actual", ms)
        )

    def budget_ebitda(ms):
        return total(budget, "revenue", ms) - total(budget, "std_cogs", ms) - total(opex, "budget", ms)

    last_year = {
        x: f"{int(x[:4]) - 1}{x[4:]}" for x in actual if f"{int(x[:4]) - 1}{x[4:]}" in set(sales.month)
    }
    with_stock = [x for x in months if x in set(stock.month)]
    revenue, budget_revenue, ly = (
        total(sales, "revenue", months),
        total(budget, "revenue", both),
        total(sales, "revenue", list(last_year.values())),
    )
    return {
        "Revenue": revenue,
        "Budget Revenue": budget_revenue,
        "Revenue vs Budget": total(sales, "revenue", both) - budget_revenue,
        "Gross Margin %": (
            100 * (revenue - total(sales, "std_cogs", months) - total(prod, "variance", months)) / revenue
            if revenue
            else None
        ),
        "EBITDA": ebitda(months),
        "EBITDA vs Budget": ebitda(both) - budget_ebitda(both),
        "Inventory Value": total(stock, "closing_value", with_stock[-1:]),
        "Revenue LY": ly,
        "Revenue vs LY %": 100 * (total(sales, "revenue", list(last_year)) / ly - 1) if ly else None,
    }


def main():
    everything, y2026 = measures(lambda d: d.year > 0), measures(lambda d: d.year == 2026)
    dax = (ROOT / "powerbi" / "DAX_measures.txt").read_text(encoding="utf-8")
    bad = []
    first, second = dax.split("Expected values with no filter:")[1].split("With year 2026 selected:")
    second = second.split("\n")[0]
    for got, text, names in (
        (
            everything,
            first,
            (
                "Revenue",
                "Budget Revenue",
                "Revenue vs Budget",
                "Inventory Value",
                "Revenue LY",
                "Revenue vs LY %",
            ),
        ),
        (y2026, second, ("Revenue", "Gross Margin %", "EBITDA", "EBITDA vs Budget")),
    ):
        for name in names:
            written = float(
                re.search(rf"(?:^|[|/]) *{re.escape(name)} (-?[\d,.]*\d)", text, re.M)
                .group(1)
                .replace(",", "")
            )
            if abs(written - got[name]) > (0.051 if "%" in name else 0.006):
                bad.append(f"{name}: file says {written}, calculated {got[name]:.2f}")
    for m, r in kpi.set_index("month").iterrows():  # one month at a time, against the warehouse view
        got = measures(lambda d: d.month == m)
        pairs = [
            ("Revenue", r.revenue),
            ("Inventory Value", r.inventory_value),
            ("Gross Margin %", r.gross_margin_pct),
        ]
        if m >= "2026":
            pairs.append(("Revenue vs LY %", r.revenue_yoy_pct))
        bad += [
            f"{m} {n}: warehouse {v}, calculated {got[n]:.2f}"
            for n, v in pairs
            if abs(got[n] - v) > (0.051 if "%" in n else 0.011)
        ]
    code = "\n".join(l.split("//")[0] for l in dax.splitlines())
    if "LASTDATE" in code:
        bad.append("LASTDATE returns 31 December 2026, where the stock is blank")
    return bad


def dax_measures():
    """Name and formula of each measure in DAX_measures.txt, without comments."""
    out, name = {}, None
    for line in (ROOT / "powerbi" / "DAX_measures.txt").read_text(encoding="utf-8").splitlines():
        line = re.sub(r"\s*//.*$", "", line).rstrip()
        new = re.match(r"(?!VAR |RETURN )([A-Z][A-Za-z0-9 %]*?) =(?: (.*))?$", line)
        if new:
            name = new[1]
            out[name] = [new[2]] if new[2] else []
        elif line.strip() and name:
            out[name].append(line)
    return {n: "\n".join(e) for n, e in out.items()}


def report():
    """The data model and the pages of Navaro.pbip."""
    bad = []
    pbi = ROOT / "powerbi"

    def read(p):
        return json.loads(p.read_text(encoding="utf-8"))

    project = read(pbi / "Navaro.pbip")
    folder = pbi / project["artifacts"][0]["report"]["path"]
    source = (folder / read(folder / "definition.pbir")["datasetReference"]["byPath"]["path"]).resolve()
    model = read(source / "model.bim")["model"]
    tables = {t["name"]: t for t in model["tables"]}
    columns = {n: {c["name"] for c in t["columns"]} for n, t in tables.items()}
    formulas = {
        m["name"]: m["expression"] if isinstance(m["expression"], str) else "\n".join(m["expression"])
        for t in tables.values()
        for m in t.get("measures", [])
    }
    if formulas != dax_measures():
        bad.append("the formulas in the model are not the ones in DAX_measures.txt")
    for n, t in tables.items():
        if {m["name"].lower() for m in t.get("measures", [])} & {c.lower() for c in columns[n]}:
            bad.append(f"{n}: a formula has the same name as a column")
        if n == "_Measures":
            continue
        code = "\n".join(t["partitions"][0]["source"]["expression"])
        header = set(load(n).columns)
        added = set(re.findall(r'Table\.AddColumn \( \w+, "([^"]+)"', code))
        typed = set(re.findall(r'\{ "([^"]+)", (?:type|Int64)', code))
        if f'DataFolder & "{n}.csv"' not in code or columns[n] != header | added or typed != header:
            bad.append(f"{n}: the columns are not those of the exported file")
        if code.count("(") != code.count(")") or code.count("{") != code.count("}"):
            bad.append(f"{n}: brackets do not match")
    for r in model["relationships"]:
        many, one = load(r["fromTable"])[r["fromColumn"]], load(r["toTable"])[r["toColumn"]]
        if one.duplicated().any() or not set(many) <= set(one):
            bad.append(f"relationship {r['fromTable']} to {r['toTable']}")
    for n, code in formulas.items():
        if code.count("(") != code.count(")"):
            bad.append(f"{n}: brackets do not match")
        bad += [
            f"{n}: {t}[{c}] does not exist"
            for t, c in re.findall(r"(\w+)\[([^\]]+)\]", code)
            if c not in columns.get(t, ())
        ]
        bad += [
            f"{n}: [{m}] does not exist"
            for m in re.findall(r"(?<!\w)\[([^\]]+)\]", code)
            if m not in formulas
        ]
    pages = read(folder / "definition" / "pages" / "pages.json")["pageOrder"]
    found = {p.parent.name for p in (folder / "definition" / "pages").glob("*/page.json")}
    if set(pages) != found or len(pages) != 5:
        bad.append("the list of pages does not match the page files")

    def fields(o):
        if isinstance(o, dict):
            for kind in ("Column", "Measure"):
                f = o.get(kind)
                if isinstance(f, dict) and "Entity" in f["Expression"]["SourceRef"]:
                    yield kind, f["Expression"]["SourceRef"]["Entity"], f["Property"]
            for v in o.values():
                yield from fields(v)
        elif isinstance(o, list):
            for v in o:
                yield from fields(v)

    visuals = sorted((folder / "definition" / "pages").glob("*/visuals/*/visual.json"))
    used = set()
    for f in [folder / "definition" / "report.json", *visuals]:
        for kind, t, name in fields(read(f)):
            used.add(name)
            if name not in (columns.get(t, ()) if kind == "Column" else formulas):
                bad.append(f"{f.parent.name}: {t}[{name}] does not exist")
    if len(visuals) < 30 or not {"Revenue", "EBITDA", "Inventory Value"} <= used:
        bad.append("some visuals are missing")
    if len(list((ROOT / "reports" / "pictures").glob("power_bi_[0-9]*.png"))) != len(pages):
        bad.append("there is not one picture for each page")
    return bad


if __name__ == "__main__":
    problems = main() + report()
    print("\n".join(problems) or "Power BI: all values agree, and every field used in the report exists")
    sys.exit(1 if problems else 0)
