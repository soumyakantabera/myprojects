"""10 UAT test cases, run automatically against the warehouse and the recalculated Excel pack.
Writes docs/uat_results.md (expected vs actual, PASS/FAIL). Run:  python tests/test_uat.py
"""
import sqlite3, datetime, json, sys
import pandas as pd
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
con = sqlite3.connect(ROOT / "data" / "warehouse" / "navaro.db")
q = lambda s: pd.read_sql(s, con)
xl = openpyxl.load_workbook(ROOT / "excel" / "navaro_fpa_pack.xlsx", data_only=True)
if xl["Checks"]["E5"].value is None:
    sys.exit("The Excel pack has no calculated values. Open it in Excel, save it, then run:  python run_all.py --finish")
raw = pd.read_csv(ROOT / "data" / "raw" / "erp_sales.csv", sep=";", dtype=str, keep_default_na=False)
checks = {xl["Checks"].cell(r, 1).value: xl["Checks"].cell(r, 5).value for r in range(5, 14)}
R = []
def case(uid, story, req, expected, actual, ok):
    R.append((uid, story, req, expected, actual, "PASS" if ok else "FAIL"))

d = q("select count(*) n from (select invoice_no, sku, count(*) c from fact_sales group by invoice_no, sku having c > 1)").n[0]
case("UAT-01", "US-05", "Duplicate lines are removed by business key (invoice + SKU)", "0 duplicate keys in fact_sales", f"{d} duplicate keys", d == 0)

r = q("select min(invoice_date) a, max(invoice_date) b, sum(invoice_date is null) n from fact_sales").iloc[0]
case("UAT-02", "US-05", "Both date formats are parsed; no date outside Jan 2025 - Sep 2026", "no nulls, range 2025-01-01 to 2026-09-30", f"{r.n} nulls, {r.a} to {r.b}",
     r.n == 0 and r.a >= "2025-01-01" and r.b <= "2026-09-30")

dedup = raw.assign(c=raw.customer_code.str.strip().str.upper()).drop_duplicates(subset=["invoice_no", "sku"])
exp_q = int((dedup.sku.str.strip() == "").sum()); got_q = q("select count(*) n from quarantine_sales").n[0]
in_fact = q("select count(*) n from fact_sales where sku = '' or sku is null").n[0]
case("UAT-03", "US-06", "Lines with a missing SKU go to quarantine, not to the facts", f"{exp_q} in quarantine, 0 in fact_sales", f"{got_q} in quarantine, {in_fact} in fact_sales", got_q == exp_q and in_fact == 0)

log = pd.read_csv(ROOT / "data" / "export" / "etl_run_log.csv")
note = log[log.step == "R reconcile"].note.iloc[0]
rec = json.loads(note)
case("UAT-04", "US-07", "Source total = duplicates removed + quarantined + warehouse", "difference within EUR 1", f"difference EUR {rec['difference']}", abs(rec["difference"]) <= 1)

nb = q("select count(*) n, count(distinct sku) s, count(distinct channel) c, count(distinct month) m from fact_budget").iloc[0]
case("UAT-05", "US-01", "Wide budget is unpivoted to one row per SKU, channel and month", "1,080 rows = 30 SKUs x 3 channels x 12 months", f"{nb.n:,} rows = {nb.s} x {nb.c} x {nb.m}", nb.n == 1080 and nb.s * nb.c * nb.m == 1080)

case("UAT-06", "US-02", "Price-volume-mix effects add up to the revenue change", "Checks sheet: OK", checks.get("PVM: bridge total = revenue change"), checks.get("PVM: bridge total = revenue change") == "OK")

case("UAT-07", "US-03", "Excel standard cost variances equal the warehouse total", "Checks sheet: OK", checks.get("Cost variances: Excel total = warehouse (SQL) total"), checks.get("Cost variances: Excel total = warehouse (SQL) total") == "OK")

inv = q("select * from fact_inventory")
neg = int((inv.closing_qty < 0).sum())
roll = inv.groupby("sku").apply(lambda g: g.opening_qty.iloc[0] + g.in_qty.sum() - g.out_qty.sum() - g.closing_qty.iloc[-1]).abs().max()
case("UAT-08", "US-08", "Inventory rolls forward: opening + in - out = closing, never negative", "0 negative months, max roll-forward gap 0", f"{neg} negative, max gap {roll}", neg == 0 and roll == 0)

ar = pd.read_excel(ROOT / "data" / "raw" / "erp_operations.xlsx", sheet_name="receivables", parse_dates=["invoice_date", "paid_date"])
ar = ar[ar.invoice_no.isin(q("select invoice_no from fact_sales").invoice_no)]
me = pd.Timestamp("2026-09-30")
open_ = ar[(ar.invoice_date <= me) & (ar.paid_date.isna() | (ar.paid_date > me))].gross_amount.sum()
rev3 = q("select sum(revenue) v from fact_sales where month between '2026-07' and '2026-09'").v[0]
dso_indep = open_ / (rev3 * 1.22) * 91
dso_view = q("select dso_days from v_kpi_monthly where month = '2026-09'").dso_days[0]
case("UAT-09", "US-09", "DSO in the warehouse matches an independent recalculation from raw receivables", "difference within 0.1 days", f"view {dso_view}, independent {dso_indep:.1f}", abs(dso_view - dso_indep) <= 0.1)

cc = xl["Cash_Calendar"]
flags = {}
for row in cc.iter_rows(values_only=True):
    if row[0] == "Below minimum buffer?":
        flags = dict(zip([h for h in next(r for r in cc.iter_rows(values_only=True) if r[0] == "Line")[2:]], row[2:]))
ok_cash = checks.get("Cash: closing Sep-27 = opening + all net flows") == "OK"
case("UAT-10", "US-10", "Cash calendar ties and flags months below the EUR 1m buffer", "Checks OK; December flagged (13th month + VAT advance + loan)",
     f"Checks {checks.get('Cash: closing Sep-27 = opening + all net flows')}; flagged: {[k for k, v in flags.items() if v == 'BELOW']}", ok_cash and flags.get("Dec-26") == "BELOW")

out = ["# UAT results", "", f"Run on {datetime.date.today().isoformat()} against data/warehouse/navaro.db and the recalculated Excel pack. Made-up data.", "",
       "| ID | Story | Requirement | Expected | Actual | Result |", "|---|---|---|---|---|---|"]
out += [f"| {a} | {b} | {c} | {d_} | {e} | {f} |" for a, b, c, d_, e, f in R]
passed = sum(r[5] == "PASS" for r in R)
out += ["", f"**{passed} of {len(R)} passed.**", "", "One defect was found and fixed while building the project. Comparing whole rows found only 53 of the 101 duplicated lines, because the second copy often had a different date format, extra spaces in the customer code or a decimal comma. Duplicates are now removed after cleaning, by invoice number and product code."]
(ROOT / "docs" / "uat_results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
for r_ in R: print(r_[0], r_[5], "|", r_[4])
print(f"{passed}/{len(R)}")
sys.exit(0 if passed == len(R) else 1)
