"""Builds excel/navaro_fpa_pack.xlsx from the database. The inputs are blue, and everything else is a formula.

Run it with:  python src/build_excel.py
"""

import sqlite3
import sys
import numpy as np
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import CellIsRule

ROOT = Path(__file__).resolve().parents[1]
con = sqlite3.connect(ROOT / "data" / "warehouse" / "navaro.db")


def q(sql):
    return pd.read_sql(sql, con)


OUT = ROOT / "excel" / "navaro_fpa_pack.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

F = "IBM Plex Sans Condensed"
BLUE, BLACK, WHITE = (
    Font(name=F, color="1F4E9E", size=10),
    Font(name=F, size=10),
    Font(name=F, color="FFFFFF", bold=True, size=10),
)
BOLD, TITLE, NOTE = (
    Font(name=F, bold=True, size=10),
    Font(name="IBM Plex Sans Condensed", bold=True, size=13, color="1B2A41"),
    Font(name=F, italic=True, size=9, color="666666"),
)
HEAD = PatternFill("solid", fgColor="1F5F8B")
INFILL = PatternFill("solid", fgColor="EEF3FA")
TOT = PatternFill("solid", fgColor="E7EEF6")
THIN = Border(bottom=Side(style="thin", color="B9C4D0"))
EUR, PCT, NUM, DEC = "#,##0;[Red]-#,##0", "0.0%;[Red]-0.0%", "#,##0", "0.000"
wb = Workbook()


def sheet(name, title, note):
    ws = wb.create_sheet(name)
    ws["A1"] = title
    ws["A1"].font = TITLE
    ws["A2"] = note
    ws["A2"].font = NOTE
    ws.sheet_view.showGridLines = False
    return ws


def header(ws, row, cols, start=1):
    for j, c in enumerate(cols):
        cell = ws.cell(row, start + j, c)
        cell.font = WHITE
        cell.fill = HEAD
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 30


def put(ws, r, c, v, fmt=None, inp=False, bold=False, fill=None):
    cell = ws.cell(r, c, v)
    cell.font = BOLD if bold else (BLUE if inp else BLACK)
    if fmt:
        cell.number_format = fmt
    if inp:
        cell.fill = INFILL
    if fill:
        cell.fill = fill
    return cell


def widths(ws, ws_w):
    for i, w in enumerate(ws_w, 1):
        ws.column_dimensions[L(i)].width = w


# README
ws = wb.active
ws.title = "README"
ws.sheet_view.showGridLines = False
lines = [
    ("Navaro Casa: budget and actual results, January to September 2026", TITLE),
    (
        "Navaro Casa is a made-up company and all figures are made up (created by src/generate_data.py, loaded by src/etl.py).",
        Font(name=F, bold=True, color="B00020"),
    ),
    ("", BLACK),
    ("How to read it", BOLD),
    (
        "Blue cells on a light background are inputs loaded from the data warehouse (data/warehouse/navaro.db). Black cells are formulas, so click on one to see how I calculate it.",
        BLACK,
    ),
    (
        "Every sheet goes back to the Checks sheet. If a check says CHECK instead of OK, two totals do not agree.",
        BLACK,
    ),
    ("", BLACK),
    ("Sheets", BOLD),
    ("PnL_BvA - monthly revenue budget vs actual, and the year-to-date P&L down to EBITDA", BLACK),
    ("PVM_Bridge - price-volume-mix bridge by product family (why revenue missed budget)", BLACK),
    (
        "Cost_Variances - standard cost variances by SKU: material price and usage, labour rate and efficiency, overhead",
        BLACK,
    ),
    ("Margin - contribution margin by family and channel, ranked", BLACK),
    (
        "Cash_Calendar - 12-month Italian cash calendar: collections with payment delays, VAT on the 16th, VAT advance on 27 Dec, 13th and 14th month",
        BLACK,
    ),
    (
        "Inventory - ABC classification, safety stock and reorder points for the top 10 SKUs, slow movers, DIO trend",
        BLACK,
    ),
    (
        "KPIs - the 12 KPIs year to date; KPI_Dictionary - definition, formula, source and owner of each",
        BLACK,
    ),
    ("Charts - the charts of the documents, one after another, each next to its data", BLACK),
    ("Checks - reconciliations that must all say OK", BLACK),
    (
        "Close_Checklist - 5-day month-end close calendar (chiusura mensile) and 10 key controls with live status",
        BLACK,
    ),
]
for i, (t, f) in enumerate(lines, 1):
    ws.cell(i, 1, t).font = f
ws.column_dimensions["A"].width = 130

# PnL_BvA
ws = sheet(
    "PnL_BvA", "Revenue budget vs actual by month, and YTD P&L", "2026 actuals Jan-Sep vs FY2026 budget. EUR."
)
k = q("select month, revenue, bud_revenue from v_kpi_monthly where month >= '2026-01'")
header(ws, 4, ["Month", "Budget revenue", "Actual revenue", "Variance", "Variance %"])
r0 = 5
for i, row in k.iterrows():
    r = r0 + i
    put(ws, r, 1, row.month)
    put(ws, r, 2, row.bud_revenue, EUR, inp=True)
    put(ws, r, 3, row.revenue, EUR, inp=True)
    put(ws, r, 4, f"=C{r}-B{r}", EUR)
    put(ws, r, 5, f'=IF(B{r}=0,"",D{r}/B{r})', PCT)
rt = r0 + len(k)
put(ws, rt, 1, "YTD Jan-Sep", bold=True, fill=TOT)
for c in (2, 3, 4):
    put(ws, rt, c, f"=SUM({L(c)}{r0}:{L(c)}{rt-1})", EUR, bold=True, fill=TOT)
put(ws, rt, 5, f'=IF(B{rt}=0,"",D{rt}/B{rt})', PCT, bold=True, fill=TOT)
BVA_YTD = rt
# YTD P&L
pl = q(
    """select (select sum(revenue) from fact_sales where month between '2026-01' and '2026-09') rev_a,
                 (select sum(revenue) from fact_budget where month between '2026-01' and '2026-09') rev_b,
                 (select sum(std_cogs) from fact_sales where month between '2026-01' and '2026-09') cogs_a,
                 (select sum(std_cogs) from fact_budget where month between '2026-01' and '2026-09') cogs_b,
                 (select sum(mat_price_var+mat_usage_var+lab_rate_var+lab_eff_var+oh_eff_var) from fact_production where month between '2026-01' and '2026-09') pv_a,
                 (select sum(actual) from fact_opex where month between '2026-01' and '2026-09') opex_a,
                 (select sum(budget) from fact_opex where month between '2026-01' and '2026-09') opex_b"""
).iloc[0]
s = rt + 3
put(ws, s - 1, 1, "Year-to-date P&L (Jan-Sep 2026)", bold=True)
header(ws, s, ["Line", "Budget", "Actual", "Variance", "Variance %"])
put(ws, s + 1, 1, "Revenue")
put(ws, s + 1, 2, f"=B{BVA_YTD}", EUR)
put(ws, s + 1, 3, f"=C{BVA_YTD}", EUR)
put(ws, s + 2, 1, "Cost of goods sold at standard")
put(ws, s + 2, 2, -pl.cogs_b, EUR, inp=True)
put(ws, s + 2, 3, -pl.cogs_a, EUR, inp=True)
put(ws, s + 3, 1, "Production cost variances")
put(ws, s + 3, 2, 0, EUR, inp=True)
put(ws, s + 3, 3, "=-Cost_Variances!J{TOTROW}", EUR)
put(ws, s + 4, 1, "Gross margin", bold=True)
put(ws, s + 4, 2, f"=SUM(B{s+1}:B{s+3})", EUR, bold=True)
put(ws, s + 4, 3, f"=SUM(C{s+1}:C{s+3})", EUR, bold=True)
put(ws, s + 5, 1, "Gross margin %")
put(ws, s + 5, 2, f"=B{s+4}/B{s+1}", PCT)
put(ws, s + 5, 3, f"=C{s+4}/C{s+1}", PCT)
put(ws, s + 6, 1, "Operating expenses")
put(ws, s + 6, 2, -pl.opex_b, EUR, inp=True)
put(ws, s + 6, 3, -pl.opex_a, EUR, inp=True)
put(ws, s + 7, 1, "EBITDA (approx.)", bold=True)
put(ws, s + 7, 2, f"=B{s+4}+B{s+6}", EUR, bold=True)
put(ws, s + 7, 3, f"=C{s+4}+C{s+6}", EUR, bold=True)
put(ws, s + 8, 1, "EBITDA margin %")
put(ws, s + 8, 2, f"=B{s+7}/B{s+1}", PCT)
put(ws, s + 8, 3, f"=C{s+7}/C{s+1}", PCT)
for r in range(s + 1, s + 9):
    if r not in (s + 5, s + 8):
        put(ws, r, 4, f"=C{r}-B{r}", EUR)
        put(ws, r, 5, f'=IF(B{r}=0,"",D{r}/ABS(B{r}))', PCT)
PL = dict(rev=s + 1, gm=s + 4, ebitda=s + 7)
cc0 = s + 11
put(ws, cc0 - 1, 1, "Operating expenses by cost centre, YTD Jan-Sep 2026 (centri di costo)", bold=True)
header(ws, cc0, ["Cost centre", "Budget", "Actual", "Variance (+ = overspend)", "Variance %"])
ccq = q(
    "select cost_centre, sum(budget) b, sum(actual) a from fact_opex where month between '2026-01' and '2026-09' group by cost_centre order by cost_centre"
)
for i, row in ccq.iterrows():
    r = cc0 + 1 + i
    put(ws, r, 1, row.cost_centre)
    put(ws, r, 2, float(row.b), EUR, inp=True)
    put(ws, r, 3, float(row.a), EUR, inp=True)
    put(ws, r, 4, f"=C{r}-B{r}", EUR)
    put(ws, r, 5, f'=IF(B{r}=0,"",D{r}/B{r})', PCT)
cct = cc0 + 1 + len(ccq)
put(ws, cct, 1, "Total", bold=True, fill=TOT)
for c in (2, 3, 4):
    put(ws, cct, c, f"=SUM({L(c)}{cc0+1}:{L(c)}{cct-1})", EUR, bold=True, fill=TOT)
put(ws, cct, 5, f'=IF(B{cct}=0,"",D{cct}/B{cct})', PCT, bold=True, fill=TOT)
PL["cc_tot"] = cct
widths(ws, [30, 16, 16, 14, 12])

# PVM_Bridge
ws = sheet(
    "PVM_Bridge",
    "Price-volume-mix bridge by product family, YTD Jan-Sep 2026",
    "Volume = (Qa total - Qb total) x budget share x budget price; Mix = Qa total x (actual share - budget share) x budget price; Price = Qa x (actual price - budget price).",
)
pv = q(
    "select family, budget_qty, budget_revenue, actual_qty, actual_revenue from v_pvm_family_ytd order by family"
)
cols = [
    "Family",
    "Budget qty",
    "Budget revenue",
    "Actual qty",
    "Actual revenue",
    "Budget price",
    "Actual price",
    "Budget share",
    "Actual share",
    "Volume effect",
    "Mix effect",
    "Price effect",
    "Total change",
]
header(ws, 4, cols)
r0 = 5
n = len(pv)
rt = r0 + n
for i, row in pv.iterrows():
    r = r0 + i
    put(ws, r, 1, row.family)
    put(ws, r, 2, row.budget_qty, NUM, inp=True)
    put(ws, r, 3, row.budget_revenue, EUR, inp=True)
    put(ws, r, 4, row.actual_qty, NUM, inp=True)
    put(ws, r, 5, row.actual_revenue, EUR, inp=True)
    put(ws, r, 6, f"=C{r}/B{r}", DEC)
    put(ws, r, 7, f"=E{r}/D{r}", DEC)
    put(ws, r, 8, f"=B{r}/$B${rt}", PCT)
    put(ws, r, 9, f"=D{r}/$D${rt}", PCT)
    put(ws, r, 10, f"=($D${rt}-$B${rt})*H{r}*F{r}", EUR)
    put(ws, r, 11, f"=$D${rt}*(I{r}-H{r})*F{r}", EUR)
    put(ws, r, 12, f"=D{r}*(G{r}-F{r})", EUR)
    put(ws, r, 13, f"=SUM(J{r}:L{r})", EUR)
put(ws, rt, 1, "Total", bold=True, fill=TOT)
for c in (2, 3, 4, 5, 10, 11, 12, 13):
    put(ws, rt, c, f"=SUM({L(c)}{r0}:{L(c)}{rt-1})", NUM if c in (2, 4) else EUR, bold=True, fill=TOT)
put(ws, rt + 2, 1, "Revenue change (actual - budget)")
put(ws, rt + 2, 2, f"=E{rt}-C{rt}", EUR)
put(ws, rt + 3, 1, "Bridge total - revenue change (must be 0)")
put(ws, rt + 3, 2, f"=M{rt}-B{rt+2}", EUR)
PVM = dict(tot=rt, chk=rt + 3)
widths(ws, [20] + [13] * 12)

# Cost_Variances
ws = sheet(
    "Cost_Variances",
    "Standard cost variances by produced SKU, YTD Jan-Sep 2026",
    "Material price = (AP - SP) x AQ; usage = (AQ - SQ) x SP; labour rate = (AR - SR) x AH; efficiency = (AH - SH) x SR; overhead efficiency = (AH - SH) x OH rate. Positive = unfavourable.",
)
cv = q(
    """select f.sku, sum(actual_mat_kg) aq, sum(actual_mat_kg*actual_mat_price)/sum(actual_mat_kg) ap, sum(std_qty_mat) sq, max(std_mat_price) sp,
                 sum(actual_hours) ah, sum(actual_hours*actual_rate)/sum(actual_hours) ar, sum(std_hours_allowed) sh, max(std_rate) sr, max(overhead_per_hour) oh
          from fact_production f where month between '2026-01' and '2026-09' group by f.sku order by f.sku"""
)
cols = [
    "SKU",
    "AQ kg",
    "AP EUR/kg",
    "SQ kg",
    "SP EUR/kg",
    "Mat. price var",
    "Mat. usage var",
    "AH hours",
    "AR EUR/h",
    "Total variance",
    "SH hours",
    "SR EUR/h",
    "OH EUR/h",
    "Lab. rate var",
    "Lab. eff. var",
    "OH eff. var",
]
header(ws, 4, cols)
r0 = 5
rt = r0 + len(cv)
for i, row in cv.iterrows():
    r = r0 + i
    put(ws, r, 1, row.sku)
    for c, v, f in [
        (2, row.aq, NUM),
        (3, row.ap, DEC),
        (4, row.sq, NUM),
        (5, row.sp, DEC),
        (8, row.ah, NUM),
        (9, row.ar, DEC),
        (11, row.sh, NUM),
        (12, row.sr, DEC),
        (13, row.oh, DEC),
    ]:
        put(ws, r, c, float(v), f, inp=True)
    put(ws, r, 6, f"=(C{r}-E{r})*B{r}", EUR)
    put(ws, r, 7, f"=(B{r}-D{r})*E{r}", EUR)
    put(ws, r, 14, f"=(I{r}-L{r})*H{r}", EUR)
    put(ws, r, 15, f"=(H{r}-K{r})*L{r}", EUR)
    put(ws, r, 16, f"=(H{r}-K{r})*M{r}", EUR)
    put(ws, r, 10, f"=F{r}+G{r}+N{r}+O{r}+P{r}", EUR)
put(ws, rt, 1, "Total", bold=True, fill=TOT)
for c in (6, 7, 10, 14, 15, 16):
    put(ws, rt, c, f"=SUM({L(c)}{r0}:{L(c)}{rt-1})", EUR, bold=True, fill=TOT)
sqlv = q(
    "select sum(mat_price_var+mat_usage_var+lab_rate_var+lab_eff_var+oh_eff_var) v from fact_production where month between '2026-01' and '2026-09'"
).v[0]
put(ws, rt + 2, 1, "Warehouse total (SQL)")
put(ws, rt + 2, 10, float(sqlv), EUR, inp=True)
TOTROW = rt
wb["PnL_BvA"][f"C{PL['rev'] + 2}"] = f"=-Cost_Variances!J{TOTROW}"
CV = dict(tot=rt, sql=rt + 2)
widths(ws, [8] + [12] * 15)

# Margin
ws = sheet(
    "Margin",
    "Contribution margin by product family and channel, YTD Jan-Sep 2026",
    "Contribution = revenue - cost of goods sold at standard. Rank 1 = lowest margin %.",
)
mg = q(
    """select p.family, f.channel, sum(f.revenue) rev, sum(f.std_cogs) cogs from fact_sales f join dim_product p using (sku)
          where month between '2026-01' and '2026-09' group by p.family, f.channel order by p.family, f.channel"""
)
header(
    ws,
    4,
    ["Family", "Channel", "Revenue", "Std COGS", "Contribution", "Contribution %", "Rank (1 = lowest %)"],
)
r0 = 5
rt = r0 + len(mg)
for i, row in mg.iterrows():
    r = r0 + i
    put(ws, r, 1, row.family)
    put(ws, r, 2, row.channel)
    put(ws, r, 3, round(row.rev, 2), EUR, inp=True)
    put(ws, r, 4, round(row.cogs, 2), EUR, inp=True)
    put(ws, r, 5, f"=C{r}-D{r}", EUR)
    put(ws, r, 6, f"=E{r}/C{r}", PCT)
    put(ws, r, 7, f"=RANK(F{r},$F${r0}:$F${rt-1},1)", NUM)
put(ws, rt, 1, "Total", bold=True, fill=TOT)
for c in (3, 4, 5):
    put(ws, rt, c, f"=SUM({L(c)}{r0}:{L(c)}{rt-1})", EUR, bold=True, fill=TOT)
put(ws, rt, 6, f"=E{rt}/C{rt}", PCT, bold=True, fill=TOT)
MG = dict(tot=rt)
widths(ws, [18, 13, 14, 14, 14, 13, 16])

# Cash_Calendar
ws = sheet(
    "Cash_Calendar",
    "12-month Italian cash calendar, Oct 2026 - Sep 2027",
    "Assumptions in blue (change them to test scenarios). Payroll with 14 monthly payments, as in the commerce contract (CCNL Commercio): 13th in December, 14th in July. The contract of the chemical industry has 13, so July would have no extra payment. December stays the same. VAT settled monthly on the 16th of the next month; VAT advance on 27 December = 88% of last December's VAT (historical method).",
)
oct_dec_bud = q(
    "select month, sum(revenue) r from fact_budget where month between '2026-10' and '2026-12' group by month order by month"
).r.tolist()
ytd_ratio = pl.rev_a / pl.rev_b
ly = q(
    "select month, sum(revenue) r from fact_sales where month between '2025-10' and '2026-09' group by month order by month"
).r.tolist()
ar_open = q("select sum(gross_amount) v from fact_ar_ageing where month = '2026-09'").v[0]
dec25_rev = q("select sum(revenue) v from fact_sales where month = '2025-12'").v[0]
A = [
    ("Opening cash 1 Oct 2026", 1_200_000, EUR),
    ("Open receivables at 30 Sep 2026 (gross, from AR ageing)", round(ar_open, 2), EUR),
    ("  of which collected in Oct / Nov / Dec", None, None),
    ("Collected in Oct", 0.50, PCT),
    ("Collected in Nov", 0.35, PCT),
    ("Collected in Dec", 0.15, PCT),
    ("New sales collected in month +1", 0.45, PCT),
    ("New sales collected in month +2", 0.40, PCT),
    ("New sales collected in month +3", 0.15, PCT),
    ("Revenue forecast Oct-Dec 2026 = budget x YTD actual/budget ratio", round(ytd_ratio, 4), DEC),
    ("Growth 2027 vs same month last year", 0.03, PCT),
    ("Purchases as % of revenue (materials, packaging, traded goods)", 0.46, PCT),
    ("Suppliers paid after (months)", 2, NUM),
    ("VAT rate", 0.22, PCT),
    ("Monthly payroll cash (all staff, incl. contributions)", 880_000, EUR),
    ("Other operating payments per month", 420_000, EUR),
    ("Corporate tax instalment (IRES/IRAP), June and November", 650_000, EUR),
    ("Loan repayment, quarterly (Dec, Mar, Jun, Sep)", 300_000, EUR),
    ("December 2025 VAT liability (for the 27 Dec advance)", round(dec25_rev * 0.22 * (1 - 0.46), 2), EUR),
    ("VAT advance % (historical method)", 0.88, PCT),
    ("Minimum cash buffer", 1_000_000, EUR),
]
for i, (lab, v, f) in enumerate(A):
    put(ws, 4 + i, 1, lab)
    if v is not None:
        put(ws, 4 + i, 3, v, f, inp=True)
a = {lab: f"$C${4+i}" for i, (lab, v, f) in enumerate(A)}


def ref(key):
    return [v for k_, v in a.items() if k_.startswith(key)][0]


H0 = 4 + len(A) + 2
months = pd.period_range("2026-10", "2027-09", freq="M")
put(ws, H0 - 1, 1, "Cash calendar (EUR)", bold=True)
header(ws, H0, ["Line", "Basis"] + [m.strftime("%b-%y") for m in months])
rows = [
    "Revenue (net)",
    "Collections: open receivables",
    "Collections: new sales",
    "Total receipts",
    "Purchases (net)",
    "Supplier payments (gross)",
    "Payroll",
    "13th / 14th month",
    "Other operating payments",
    "Corporate tax instalments",
    "Loan repayment",
    "Monthly VAT settlement (16th)",
    "VAT advance (27 Dec)",
    "Total payments",
    "Net cash flow",
    "Opening cash",
    "Closing cash",
    "Below minimum buffer?",
]
R = {name: H0 + 1 + i for i, name in enumerate(rows)}
for name, r in R.items():
    put(ws, r, 1, name, bold=name in ("Total receipts", "Total payments", "Closing cash"))
put(ws, R["Revenue (net)"], 2, "budget x ratio, then LY x growth")
put(ws, R["Supplier payments (gross)"], 2, "purchases x 1.22, paid +2 months")
put(ws, R["Monthly VAT settlement (16th)"], 2, "last month's output - input VAT")
put(ws, R["13th / 14th month"], 2, "1 extra payroll in Dec and Jul")
put(ws, R["Corporate tax instalments"], 2, "balance + advances, Jun and Nov")
put(ws, R["Loan repayment"], 2, "quarterly")
put(ws, R["Collections: new sales"], 2, "gross revenue with payment lags")
first_col = 3
for j, m in enumerate(months):
    c = first_col + j
    col = L(c)
    # revenue
    if j < 3:
        put(ws, R["Revenue (net)"], c, f"={round(oct_dec_bud[j], 2)}*{ref('Revenue forecast')}", EUR)
    else:
        put(ws, R["Revenue (net)"], c, f"={round(ly[j], 2)}*(1+{ref('Growth 2027')})", EUR)
    # invoices still to be collected
    if j < 3:
        put(
            ws,
            R["Collections: open receivables"],
            c,
            f"={ref('Open receivables')}*{ref(['Collected in Oct', 'Collected in Nov', 'Collected in Dec'][j])}",
            EUR,
        )
    else:
        put(ws, R["Collections: open receivables"], c, 0, EUR)
    terms = []
    for lag, key in (
        (1, "New sales collected in month +1"),
        (2, "New sales collected in month +2"),
        (3, "New sales collected in month +3"),
    ):
        if j - lag >= 0:
            terms.append(f"{L(c-lag)}{R['Revenue (net)']}*(1+{ref('VAT rate')})*{ref(key)}")
    put(ws, R["Collections: new sales"], c, "=" + ("+".join(terms) if terms else "0"), EUR)
    put(
        ws,
        R["Total receipts"],
        c,
        f"={col}{R['Collections: open receivables']}+{col}{R['Collections: new sales']}",
        EUR,
        bold=True,
    )
    put(ws, R["Purchases (net)"], c, f"={col}{R['Revenue (net)']}*{ref('Purchases as')}", EUR)
    # suppliers: October and November pay for August and September, estimated as the same % of revenue
    if j < 2:
        put(
            ws,
            R["Supplier payments (gross)"],
            c,
            f"={round(ly[10 + j], 2)}*{ref('Purchases as')}*(1+{ref('VAT rate')})",
            EUR,
        )
    else:
        put(
            ws,
            R["Supplier payments (gross)"],
            c,
            f"={L(c-2)}{R['Purchases (net)']}*(1+{ref('VAT rate')})",
            EUR,
        )
    put(ws, R["Payroll"], c, f"={ref('Monthly payroll')}", EUR)
    put(ws, R["13th / 14th month"], c, f"={ref('Monthly payroll')}" if m.month in (12, 7) else 0, EUR)
    put(ws, R["Other operating payments"], c, f"={ref('Other operating')}", EUR)
    put(ws, R["Corporate tax instalments"], c, f"={ref('Corporate tax')}" if m.month in (6, 11) else 0, EUR)
    put(ws, R["Loan repayment"], c, f"={ref('Loan repayment')}" if m.month in (3, 6, 9, 12) else 0, EUR)
    if j == 0:
        # September VAT paid 16 Oct
        put(
            ws,
            R["Monthly VAT settlement (16th)"],
            c,
            f"={round(ly[11], 2)}*{ref('VAT rate')}*(1-{ref('Purchases as')})",
            EUR,
        )
    elif m.month == 1:
        put(
            ws,
            R["Monthly VAT settlement (16th)"],
            c,
            f"=MAX(0,({L(c-1)}{R['Revenue (net)']}-{L(c-1)}{R['Purchases (net)']})*{ref('VAT rate')}-{L(c-1)}{R['VAT advance (27 Dec)']})",
            EUR,
        )
    else:
        put(
            ws,
            R["Monthly VAT settlement (16th)"],
            c,
            f"=({L(c-1)}{R['Revenue (net)']}-{L(c-1)}{R['Purchases (net)']})*{ref('VAT rate')}",
            EUR,
        )
    put(
        ws,
        R["VAT advance (27 Dec)"],
        c,
        f"={ref('December 2025 VAT')}*{ref('VAT advance %')}" if m.month == 12 else 0,
        EUR,
    )
    put(
        ws,
        R["Total payments"],
        c,
        f"=SUM({col}{R['Supplier payments (gross)']}:{col}{R['VAT advance (27 Dec)']})",
        EUR,
        bold=True,
    )
    put(ws, R["Net cash flow"], c, f"={col}{R['Total receipts']}-{col}{R['Total payments']}", EUR)
    put(
        ws,
        R["Opening cash"],
        c,
        f"={ref('Opening cash')}" if j == 0 else f"={L(c-1)}{R['Closing cash']}",
        EUR,
    )
    put(ws, R["Closing cash"], c, f"={col}{R['Opening cash']}+{col}{R['Net cash flow']}", EUR, bold=True)
    put(
        ws, R["Below minimum buffer?"], c, f'=IF({col}{R["Closing cash"]}<{ref("Minimum cash")},"BELOW","ok")'
    )
red = PatternFill("solid", fgColor="F8D7DA")
ws.conditional_formatting.add(
    f"C{R['Below minimum buffer?']}:{L(first_col+11)}{R['Below minimum buffer?']}",
    CellIsRule(operator="equal", formula=['"BELOW"'], fill=red),
)
CASH = dict(R=R, c0=first_col)
widths(ws, [58, 30] + [12] * 12)

# Inventory
ws = sheet(
    "Inventory",
    "Inventory: ABC classification, safety stock, reorder points, slow movers",
    "ABC by 2026 YTD consumption at standard cost: A = top 80% of value, B = next 15%, C = rest. Safety stock = z x sigma(monthly demand) x SQRT(lead time in months).",
)
iv = q("""select f.sku, p.name, p.family, sum(f.std_cogs) val from fact_sales f join dim_product p using (sku)
          where month between '2026-01' and '2026-09' group by f.sku order by val desc""")
header(ws, 4, ["SKU", "Name", "Family", "Consumption value", "Share", "Cumulative share", "Class"])
r0 = 5
rt = r0 + len(iv)
for i, row in iv.iterrows():
    r = r0 + i
    put(ws, r, 1, row.sku)
    put(ws, r, 2, row["name"])
    put(ws, r, 3, row.family)
    put(ws, r, 4, round(row.val, 2), EUR, inp=True)
    put(ws, r, 5, f"=D{r}/$D${rt}", PCT)
    put(ws, r, 6, f"=SUM($E${r0}:E{r})", PCT)
    put(ws, r, 7, f'=IF(F{r}<=0.8,"A",IF(F{r}<=0.95,"B","C"))')
put(ws, rt, 1, "Total", bold=True, fill=TOT)
put(ws, rt, 4, f"=SUM(D{r0}:D{rt-1})", EUR, bold=True, fill=TOT)
INV = dict(abc_tot=rt)
s0 = rt + 3
put(ws, s0 - 1, 1, "Safety stock and reorder point, top 10 SKUs by value", bold=True)
put(ws, s0 - 1, 9, "Service level z")
put(ws, s0 - 1, 10, 1.65, DEC, inp=True)
dm = q(
    """select sku, month, sum(qty) q from fact_sales where month between '2026-01' and '2026-09' group by sku, month"""
)
stats = dm.groupby("sku").q.agg(["mean", "std"])
lead = q("select sku, lead_time_months from dim_product").set_index("sku").lead_time_months
stock = q("select sku, closing_qty from fact_inventory where month = '2026-09'").set_index("sku").closing_qty
header(
    ws,
    s0,
    [
        "SKU",
        "Avg monthly demand",
        "Sigma monthly demand",
        "Lead time (months)",
        "Safety stock",
        "Reorder point",
        "Stock 30 Sep",
        "Months of cover",
        "Action",
    ],
)
top = iv.sku.head(10).tolist()
for i, sku in enumerate(top):
    r = s0 + 1 + i
    put(ws, r, 1, sku)
    put(ws, r, 2, round(stats.loc[sku, "mean"]), NUM, inp=True)
    put(ws, r, 3, round(stats.loc[sku, "std"]), NUM, inp=True)
    put(ws, r, 4, float(lead[sku]), "0.0", inp=True)
    put(ws, r, 5, f"=$J${s0-1}*C{r}*SQRT(D{r})", NUM)
    put(ws, r, 6, f"=B{r}*D{r}+E{r}", NUM)
    put(ws, r, 7, int(stock[sku]), NUM, inp=True)
    put(ws, r, 8, f"=G{r}/B{r}", "0.0")
    put(ws, r, 9, f'=IF(G{r}<F{r},"Reorder now",IF(H{r}>3,"Excess stock","OK"))')
sm0 = s0 + 13
put(
    ws,
    sm0 - 1,
    1,
    "Slow movers: more than 6 months of cover at 30 Sep 2026 (candidates for an obsolescence provision)",
    bold=True,
)
header(
    ws,
    sm0,
    ["SKU", "Avg monthly demand Jul-Sep", "Stock 30 Sep", "Months of cover", "Stock value at standard"],
)
d3 = (
    q("select sku, sum(qty)/3.0 d from fact_sales where month between '2026-07' and '2026-09' group by sku")
    .set_index("sku")
    .d
)
cover = (stock / d3).sort_values(ascending=False)
slow = [s_ for s_ in cover.index if cover[s_] > 6]
stdc = q("select sku, std_cost from dim_product").set_index("sku").std_cost
for i, sku in enumerate(slow):
    r = sm0 + 1 + i
    put(ws, r, 1, sku)
    put(ws, r, 2, round(d3[sku]), NUM, inp=True)
    put(ws, r, 3, int(stock[sku]), NUM, inp=True)
    put(ws, r, 4, f"=C{r}/B{r}", "0.0")
    put(ws, r, 5, f"=C{r}*{round(stdc[sku], 4)}", EUR)
d0 = sm0 + len(slow) + 3
put(
    ws,
    d0 - 1,
    1,
    "Days of inventory (DIO) by month: inventory at standard / last 3 months COGS x 91",
    bold=True,
)
header(ws, d0, ["Month", "Inventory value", "DIO (days)"])
dio = q("select month, inventory_value, dio_days from v_kpi_monthly where dio_days is not null")
for i, row in dio.iterrows():
    r = d0 + 1 + i
    put(ws, r, 1, row.month)
    put(ws, r, 2, row.inventory_value, EUR, inp=True)
    put(ws, r, 3, row.dio_days, "0.0", inp=True)
widths(ws, [10, 22, 18, 18, 14, 14, 13, 13, 16, 8])
INV["slow"] = slow

# KPIs and dictionary
kp = q("select * from v_kpi_monthly where month between '2026-01' and '2026-09'")
ly9 = q("select * from v_kpi_monthly where month between '2025-01' and '2025-09'")
ws = sheet(
    "KPIs",
    "12 KPIs, year to date Jan-Sep 2026",
    "Revenue and margins link to the other sheets; working-capital KPIs are September values from the warehouse.",
)
header(ws, 4, ["#", "KPI", "YTD 2026", "Budget / LY", "Comment"])
sep = kp.iloc[-1]
K = [
    ("1", "Revenue (EUR)", f"=PnL_BvA!C{PL['rev']}", f"=PnL_BvA!B{PL['rev']}", "vs budget", EUR),
    ("2", "Revenue vs budget %", f"=PnL_BvA!E{BVA_YTD}", None, "", PCT),
    (
        "3",
        "Volume (units)",
        int(kp.volume_units.sum()),
        int(ly9.volume_units.sum()),
        "vs same period 2025",
        NUM,
    ),
    (
        "4",
        "Average net price (EUR/unit)",
        "=C5/C7",
        round(ly9.revenue.sum() / ly9.volume_units.sum(), 4),
        "vs same period 2025",
        DEC,
    ),
    (
        "5",
        "Gross margin %",
        f"=PnL_BvA!C{PL['gm']+1}",
        f"=PnL_BvA!B{PL['gm']+1}",
        "after production variances; vs budget",
        PCT,
    ),
    (
        "6",
        "Contribution % (all channels)",
        f"=Margin!F{MG['tot']}",
        None,
        "by channel on the Margin sheet",
        PCT,
    ),
    (
        "7",
        "Production cost variance (EUR, unfavourable +)",
        f"=Cost_Variances!J{CV['tot']}",
        0,
        "budget = 0",
        EUR,
    ),
    ("8", "Opex vs budget %", round((pl.opex_a - pl.opex_b) / pl.opex_b, 4), None, "", PCT),
    (
        "9",
        "EBITDA margin %",
        f"=PnL_BvA!C{PL['ebitda']+1}",
        f"=PnL_BvA!B{PL['ebitda']+1}",
        "approx.; vs budget",
        PCT,
    ),
    ("10", "DSO (days, September)", float(sep.dso_days), float(ly9.iloc[-1].dso_days), "vs Sep 2025", "0.0"),
    (
        "11",
        "Receivables more than 60 days overdue %",
        float(sep.overdue_60_pct) / 100,
        float(ly9.iloc[-1].overdue_60_pct) / 100,
        "vs Sep 2025",
        PCT,
    ),
    (
        "12",
        "DIO (days, September)",
        float(sep.dio_days),
        float(ly9.iloc[-1].dio_days),
        "vs Sep 2025: stock is building up",
        "0.0",
    ),
]
for i, (n_, name, v, b, com, f) in enumerate(K):
    r = 5 + i
    put(ws, r, 1, n_)
    put(ws, r, 2, name)
    put(ws, r, 3, v, f, inp=not str(v).startswith("="))
    put(ws, r, 5, com)
    if b is not None:
        put(ws, r, 4, b, f, inp=not str(b).startswith("="))
widths(ws, [5, 44, 16, 16, 40])

ws = sheet(
    "KPI_Dictionary", "KPI dictionary", "One definition per KPI. Same text as reports/docs/kpi_dictionary.md."
)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kpi_list import KPI_DEFS

header(ws, 4, ["#", "KPI", "Business definition", "Formula", "Source", "Owner", "Frequency"])
for i, d in enumerate(KPI_DEFS):
    for j, v in enumerate(d):
        c = ws.cell(5 + i, j + 1, v)
        c.font = BLACK
        c.alignment = Alignment(wrap_text=True, vertical="top")
widths(ws, [4, 26, 40, 44, 26, 14, 11])

# Checks
ws = sheet("Checks", "Checks: every line must say OK", "Tolerance EUR 1 (rounding).")
header(ws, 4, ["Check", "Value A", "Value B", "Difference", "Result"])
ck = [
    ("BvA: YTD actual revenue = sum of months", f"=PnL_BvA!C{BVA_YTD}", f"=SUM(PnL_BvA!C5:C{BVA_YTD-1})"),
    (
        "PVM: bridge total = revenue change",
        f"=PVM_Bridge!M{PVM['tot']}",
        f"=PVM_Bridge!E{PVM['tot']}-PVM_Bridge!C{PVM['tot']}",
    ),
    ("PVM: actual revenue = BvA actual revenue", f"=PVM_Bridge!E{PVM['tot']}", f"=PnL_BvA!C{BVA_YTD}"),
    ("PVM: budget revenue = BvA budget revenue", f"=PVM_Bridge!C{PVM['tot']}", f"=PnL_BvA!B{BVA_YTD}"),
    (
        "Cost variances: Excel total = warehouse (SQL) total",
        f"=Cost_Variances!J{CV['tot']}",
        f"=Cost_Variances!J{CV['sql']}",
    ),
    ("Margin: revenue = BvA actual revenue", f"=Margin!C{MG['tot']}", f"=PnL_BvA!C{BVA_YTD}"),
    (
        "Inventory: ABC total = margin sheet std COGS",
        f"=Inventory!D{INV['abc_tot']}",
        f"=Margin!D{MG['tot']}",
    ),
    (
        "Cash: closing Sep-27 = opening + all net flows",
        f"=Cash_Calendar!{L(CASH['c0']+11)}{CASH['R']['Closing cash']}",
        f"=Cash_Calendar!C{CASH['R']['Opening cash']}+SUM(Cash_Calendar!C{CASH['R']['Net cash flow']}:{L(CASH['c0']+11)}{CASH['R']['Net cash flow']})",
    ),
    (
        "Opex: cost centres total = P&L opex (actual)",
        f"=PnL_BvA!C{PL['cc_tot']}",
        f"=-PnL_BvA!C{PL['rev']+5}",
    ),
]
for i, (name, a_, b_) in enumerate(ck):
    r = 5 + i
    put(ws, r, 1, name)
    put(ws, r, 2, a_, EUR)
    put(ws, r, 3, b_, EUR)
    put(ws, r, 4, f"=ROUND(B{r}-C{r},2)", EUR)
    put(ws, r, 5, f'=IF(ABS(D{r})<1,"OK","CHECK")', bold=True)
ws.conditional_formatting.add(f"E5:E{4+len(ck)}", CellIsRule(operator="equal", formula=['"CHECK"'], fill=red))
widths(ws, [52, 16, 16, 12, 10])

# Close_Checklist (chiusura mensile)
import json as _json

ws = sheet(
    "Close_Checklist",
    "Month-end close (chiusura mensile): 5-day calendar and key controls, September 2026",
    "Illustrative calendar for a company this size. The status cells are formulas that read the Checks sheet and the ETL results.",
)
cal = [
    (
        "WD-1",
        "Cut-off: last delivery notes (DDT) and invoices issued; SDI rejections (scarti) cleared and resent",
        "Billing",
        "Controller",
    ),
    (
        "WD1",
        "Refresh the data: run the ETL; review the data-quality log; send quarantined lines to sales operations",
        "Data / controlling analyst",
        "Controller",
    ),
    (
        "WD1",
        "Reconcile source extracts to the warehouse (duplicates + quarantine + warehouse = source)",
        "Data / controlling analyst",
        "Controller",
    ),
    (
        "WD2",
        "Inventory: roll-forward, slow-mover review, write-down proposal at lower of cost and net realisable value (OIC 13 / IAS 2)",
        "Cost controller",
        "Controller",
    ),
    (
        "WD2",
        "Production: standard cost variances computed and tied to the warehouse",
        "Cost controller",
        "Controller",
    ),
    (
        "WD2",
        "Receivables: ageing, list of items over 60 days to credit, bad-debt provision review (fondo svalutazione crediti)",
        "Credit analyst",
        "Finance manager",
    ),
    (
        "WD3",
        "Accruals: invoices to be received (fatture da ricevere), GDO year-end rebates (premi di fine anno), payroll 13th/14th month",
        "Accounting",
        "Controller",
    ),
    (
        "WD3",
        "VAT: monthly settlement (liquidazione IVA) prepared for payment on the 16th",
        "Accounting",
        "Finance manager",
    ),
    (
        "WD4",
        "Management pack: budget vs actual, price-volume-mix, margin; all Checks OK",
        "FP&A analyst",
        "Controller",
    ),
    ("WD5", "Cash calendar updated; one-page summary and KPIs sent to the CFO", "FP&A analyst", "CFO"),
]
put(ws, 4, 1, "Close calendar", bold=True)
header(ws, 5, ["Day", "Task", "Prepared by", "Reviewed by"])
for i, (d_, task, prep, rev) in enumerate(cal):
    r = 6 + i
    for j, v in enumerate((d_, task, prep, rev)):
        c = ws.cell(r, j + 1, v)
        c.font = BLACK
        c.alignment = Alignment(wrap_text=True, vertical="top")
c0 = 6 + len(cal) + 2
put(ws, c0, 1, "Key controls", bold=True)
header(ws, c0 + 1, ["ID", "Control", "Prepared by", "Reviewed by", "Evidence", "Input", "Status"])
_log = pd.read_csv(ROOT / "data" / "export" / "etl_run_log.csv")
_rec = _json.loads(_log[_log.step == "R reconcile"].note.iloc[0])
_qn = int(q("select count(*) n from quarantine_sales").n[0])
slow_rng = f"Inventory!E{sm0+1}:E{sm0+len(INV['slow'])}" if INV["slow"] else None
ctl = [
    (
        "C1",
        "Source extracts reconcile to the warehouse within EUR 1",
        "Data analyst",
        "Controller",
        "data/export/etl_run_log.csv",
        _rec["difference"],
        'IF(ABS(F{r})<1,"OK","CHECK")',
    ),
    (
        "C2",
        "Quarantined lines reviewed and sent back to sales operations",
        "Data analyst",
        "Sales ops",
        "quarantine_sales.csv",
        _qn,
        'IF(F{r}=0,"OK","OPEN: "&F{r}&" lines to fix at source")',
    ),
    (
        "C3",
        "Revenue budget vs actual ties to the monthly detail",
        "FP&A analyst",
        "Controller",
        "Checks row 5",
        None,
        "Checks!E5",
    ),
    (
        "C4",
        "Price-volume-mix bridge equals the revenue gap",
        "FP&A analyst",
        "Controller",
        "Checks row 6",
        None,
        "Checks!E6",
    ),
    (
        "C5",
        "Standard cost variances tie to the warehouse",
        "Cost controller",
        "Controller",
        "Checks row 9",
        None,
        "Checks!E9",
    ),
    (
        "C6",
        "Margin sheet revenue ties to budget vs actual",
        "FP&A analyst",
        "Controller",
        "Checks row 10",
        None,
        "Checks!E10",
    ),
    (
        "C7",
        "Inventory valuation ties to standard cost of sales",
        "Cost controller",
        "Controller",
        "Checks row 11",
        None,
        "Checks!E11",
    ),
    (
        "C8",
        "Cash calendar rolls forward without breaks",
        "FP&A analyst",
        "Finance manager",
        "Checks row 12",
        None,
        "Checks!E12",
    ),
    (
        "C9",
        "Slow movers reviewed for a write-down (stock value at standard)",
        "Cost controller",
        "Controller",
        "Inventory sheet, slow movers",
        f"=SUM({slow_rng})" if slow_rng else 0,
        'IF(F{r}>0,"ACTION: propose write-down","OK")',
    ),
    (
        "C10",
        "Receivables over 60 days overdue below the 3% threshold",
        "Credit analyst",
        "Finance manager",
        "KPIs row 15",
        "=KPIs!C15",
        'IF(F{r}>0.03,"ACTION: escalate to credit","OK")',
    ),
]
for i, (cid, name, prep, rev, ev, inp, stat) in enumerate(ctl):
    r = c0 + 2 + i
    for j, v in enumerate((cid, name, prep, rev, ev)):
        c = ws.cell(r, j + 1, v)
        c.font = BLACK
        c.alignment = Alignment(wrap_text=True, vertical="top")
    if inp is not None:
        put(
            ws,
            r,
            6,
            inp,
            PCT if cid == "C10" else (NUM if cid == "C2" else EUR),
            inp=not str(inp).startswith("="),
        )
    put(ws, r, 7, "=" + stat.format(r=r), bold=True)
amber = PatternFill("solid", fgColor="FFF3CD")
ws.conditional_formatting.add(
    f"G{c0+2}:G{c0+1+len(ctl)}",
    CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", fgColor="D4EDDA")),
)
ws.conditional_formatting.add(
    f"G{c0+2}:G{c0+1+len(ctl)}", CellIsRule(operator="notEqual", formula=['"OK"'], fill=amber)
)
widths(ws, [7, 62, 20, 16, 26, 14, 34])

for w in wb.worksheets:
    w.freeze_panes = "A5" if w.title not in ("README",) else None
from format_workbook import colour, tidy

tidy(
    wb,
    {
        "README": "guide",
        "PnL_BvA": "result",
        "PVM_Bridge": "work",
        "Cost_Variances": "work",
        "Margin": "work",
        "Cash_Calendar": "result",
        "Inventory": "work",
        "KPIs": "result",
        "KPI_Dictionary": "guide",
        "Checks": "check",
        "Close_Checklist": "check",
    },
    "Navaro Casa: budget and results, 2026",
)
colour(wb)
wb.save(OUT)
print("saved", OUT, "| slow movers:", INV["slow"])
