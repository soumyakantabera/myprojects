"""Reads the three source files, cleans them and loads them into data/warehouse/navaro.db.

Duplicates are removed, and dates, prices and customer codes are put in one format. Lines with a missing or unknown product
code, or an unknown customer, go to a separate table, so nothing is lost. At the end the sales total of the source has to match the total
of the database plus the lines set aside. The tables are also saved as CSV for Power BI.

Run it with:  python src/etl.py
"""

import time
import sqlite3
import json
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, WH, EXP = ROOT / "data" / "raw", ROOT / "data" / "warehouse", ROOT / "data" / "export"
WH.mkdir(parents=True, exist_ok=True)
EXP.mkdir(parents=True, exist_ok=True)
CUTOFF = pd.Timestamp("2026-09-30")
log, dq = [], []
t0 = time.time()


def step(name, rows_in, rows_out, note=""):
    log.append(
        dict(
            step=name,
            rows_in=int(rows_in),
            rows_out=int(rows_out),
            note=note,
            seconds=round(time.time() - t0, 2),
        )
    )


def check(name, rows, action):
    dq.append(dict(check=name, rows_affected=int(rows), action=action))


# extract
for name in ("erp_sales.csv", "erp_operations.xlsx", "finance_budget.xlsx"):
    if not (RAW / name).exists():
        raise SystemExit(f"The file data/raw/{name} is missing.")
sales_raw = pd.read_csv(RAW / "erp_sales.csv", sep=";", dtype=str, keep_default_na=False)
ops = pd.read_excel(RAW / "erp_operations.xlsx", sheet_name=None)
fin = pd.read_excel(RAW / "finance_budget.xlsx", sheet_name=None)
products, customers = ops["products"], ops["customers"]
step("E extract erp_sales.csv", 0, len(sales_raw))
step("E extract erp_operations.xlsx (6 sheets)", 0, sum(len(v) for v in ops.values()))
step("E extract finance_budget.xlsx (2 sheets)", 0, sum(len(v) for v in fin.values()))

# validate and clean sales
s = sales_raw.copy()
n0 = len(s)
s["raw_value"] = (s.qty.astype(int) * s.net_price.str.replace(",", ".", regex=False).astype(float)).round(2)
raw_total = s.raw_value.sum()

iso = s.invoice_date.str.match(r"^\d{4}-\d{2}-\d{2}$")
check("Dates in dd/mm/yyyy instead of ISO", (~iso).sum(), "parsed with day-first format")
parsed = pd.to_datetime(s.invoice_date.where(iso), format="%Y-%m-%d", errors="coerce").fillna(
    pd.to_datetime(s.invoice_date.where(~iso), format="%d/%m/%Y", errors="coerce")
)
if parsed.isna().any():
    bad = s[parsed.isna()].iloc[0]
    raise SystemExit(
        f"erp_sales.csv: the date {bad.invoice_date} of invoice {bad.invoice_no} does not exist ({parsed.isna().sum()} line(s) in total)."
    )
s["invoice_date"] = parsed
no_sales = pd.period_range("2025-01", CUTOFF, freq="M").difference(s.invoice_date.dt.to_period("M").unique())
if len(no_sales):
    raise SystemExit(f"erp_sales.csv has no sales for {', '.join(map(str, no_sales))}. Is the file complete?")

clean_code = s.customer_code.str.strip().str.upper()
check(
    "Customer codes with spaces or lower case",
    (clean_code != s.customer_code).sum(),
    "trimmed and upper-cased",
)
s["customer_code"] = clean_code

comma = s.net_price.str.contains(",")
check("Prices with a decimal comma (Italian locale)", comma.sum(), "comma converted to point")
s["net_price"] = s.net_price.str.replace(",", ".", regex=False).astype(float)
s["list_price"] = s.list_price.astype(float)
s["qty"] = s.qty.astype(int)

# Duplicates are searched after the cleaning, because a line exported twice can have a different date format or
# customer code. Two lines are the same if the invoice number and the product are the same.
dups = s.duplicated(subset=["invoice_no", "sku"], keep="first")
exact = sales_raw.duplicated(keep="first").sum()
check(
    "Duplicate invoice lines (double export), by business key after cleaning",
    dups.sum(),
    f"removed; exact-match dedup would have caught only {exact}",
)
dup_total = s.loc[dups, "raw_value"].sum()
s = s[~dups].copy()

missing_sku = s.sku.str.strip() == ""
unknown_sku = ~missing_sku & ~s.sku.str.strip().isin(products.sku)
unknown_cust = ~s.customer_code.isin(customers.customer_code)
aside = missing_sku | unknown_sku | unknown_cust
quarantine = s[aside].copy()  # keeps raw_value for the reconciliation
quarantine["reason"] = np.select(
    [missing_sku[aside], unknown_sku[aside]], ["missing SKU code", "unknown SKU code"], "unknown customer"
)
check("Lines with a missing SKU code", missing_sku.sum(), "quarantined for the sales team to fix")
check("Lines with an unknown SKU code", unknown_sku.sum(), "quarantined for the sales team to fix")
check("Lines with an unknown customer code", (unknown_cust & ~missing_sku & ~unknown_sku).sum(), "quarantined")
s = s[~aside].copy()
check("Credit notes (TD04, negative quantity)", (s.qty < 0).sum(), "kept: valid business data")
check("Invoices dated after the 30 Sep 2026 cut-off", (s.invoice_date > CUTOFF).sum(), "none expected")
step("V clean sales", n0, len(s), f"{len(quarantine)} quarantined")

# dimensions
p = products.copy()
dim_product = p[["sku", "name", "family", "type", "std_cost", "list_price_2025", "lead_time_months"]].copy()
dim_customer = customers[
    ["customer_code", "customer_name", "channel", "region", "credit_limit", "payment_terms_days"]
].copy()
months = pd.period_range("2025-01", "2026-12", freq="M")
dim_month = pd.DataFrame(
    dict(
        month=[str(m) for m in months],
        year=[m.year for m in months],
        month_no=[m.month for m in months],
        month_end=[m.end_time.normalize().strftime("%Y-%m-%d") for m in months],
        is_actual=[int(m <= pd.Period("2026-09", "M")) for m in months],
    )
)

# fact_sales: invoice lines at standard cost
std = p.set_index("sku").std_cost
s = s.drop(columns=["raw_value"])
fact_sales = s.assign(
    month=s.invoice_date.dt.to_period("M").astype(str),
    revenue=(s.qty * s.net_price).round(2),
    list_value=(s.qty * s.list_price).round(2),
    std_cogs=(s.qty * s.sku.map(std)).round(2),
)
fact_sales = fact_sales.merge(dim_customer[["customer_code", "channel"]], on="customer_code", how="left")
fact_sales["invoice_date"] = fact_sales.invoice_date.dt.strftime("%Y-%m-%d")
step("T fact_sales", len(s), len(fact_sales))

# budget: from one column per month to one row per month
bw = fin["budget_2026"]
mcols = [c for c in bw.columns if c not in ("sku", "channel", "measure")]
bl = bw.melt(id_vars=["sku", "channel", "measure"], value_vars=mcols, var_name="mon", value_name="value")
bl["month"] = pd.to_datetime(bl.mon, format="%b-%y").dt.to_period("M").astype(str)
fact_budget = bl.pivot_table(
    index=["sku", "channel", "month"], columns="measure", values="value", aggfunc="sum"
).reset_index()
fact_budget.columns.name = None
fact_budget = fact_budget.rename(columns={"Qty": "qty", "Net price": "net_price"})
fact_budget["revenue"] = (fact_budget.qty * fact_budget.net_price).round(2)
fact_budget["std_cogs"] = (fact_budget.qty * fact_budget.sku.map(std)).round(2)
check("Budget rows unpivoted from 12 month columns", len(bw), f"{len(fact_budget)} long rows")
step("T fact_budget (unpivot)", len(bw), len(fact_budget))

# production at standard vs actual
pr = ops["production"].merge(
    p[["sku", "std_mat_kg", "std_mat_price", "std_pack", "std_hours", "std_rate", "overhead_per_hour"]],
    on="sku",
)
pr["std_qty_mat"] = pr.qty_produced * pr.std_mat_kg
pr["std_hours_allowed"] = pr.qty_produced * pr.std_hours
pr["mat_price_var"] = (
    pr.actual_mat_price - pr.std_mat_price
) * pr.actual_mat_kg  # not rounded here, only when shown
pr["mat_usage_var"] = (pr.actual_mat_kg - pr.std_qty_mat) * pr.std_mat_price
pr["lab_rate_var"] = (pr.actual_rate - pr.std_rate) * pr.actual_hours
pr["lab_eff_var"] = (pr.actual_hours - pr.std_hours_allowed) * pr.std_rate
pr["oh_eff_var"] = (pr.actual_hours - pr.std_hours_allowed) * pr.overhead_per_hour
# the bridge has no packaging part, so stop if packaging ever costs more or less than the standard
pack_gap = (pr.actual_pack_cost - pr.qty_produced * pr.std_pack).abs().max()
if pack_gap > 0.01:
    raise SystemExit(f"Packaging cost is not at standard (largest gap EUR {pack_gap:.2f}). Add a packaging variance.")
pr["std_cost_total"] = (pr.qty_produced * pr.sku.map(std)).round(2)
pr["actual_cost_total"] = (
    pr.actual_mat_kg * pr.actual_mat_price
    + pr.actual_pack_cost
    + pr.actual_hours * pr.actual_rate
    + pr.actual_hours * pr.overhead_per_hour
).round(2)
fact_production = pr[
    [
        "month",
        "sku",
        "qty_produced",
        "actual_mat_kg",
        "actual_mat_price",
        "std_qty_mat",
        "std_mat_price",
        "actual_hours",
        "actual_rate",
        "std_hours_allowed",
        "std_rate",
        "overhead_per_hour",
        "mat_price_var",
        "mat_usage_var",
        "lab_rate_var",
        "lab_eff_var",
        "oh_eff_var",
        "std_cost_total",
        "actual_cost_total",
    ]
]
step("T fact_production (standard cost variances)", len(ops["production"]), len(fact_production))

# stock at each month end, at standard cost
sold = fact_sales.groupby(["sku", "month"]).qty.sum()
made = (
    pd.concat(
        [
            ops["production"].rename(columns={"qty_produced": "q"})[["sku", "month", "q"]],
            ops["purchases"].rename(columns={"qty_received": "q"})[["sku", "month", "q"]],
        ]
    )
    .set_index(["sku", "month"])
    .q
)
inv = []
for sku, open_q in ops["opening_stock"].set_index("sku").opening_qty_2025_01.items():
    q = open_q
    for m in pd.period_range("2025-01", "2026-09", freq="M"):
        k = (sku, str(m))
        inq, outq = made.get(k, 0), sold.get(k, 0)
        close = q + inq - outq
        inv.append(
            dict(
                sku=sku,
                month=str(m),
                opening_qty=q,
                in_qty=inq,
                out_qty=outq,
                closing_qty=close,
                closing_value=round(close * std[sku], 2),
            )
        )
        q = close
fact_inventory = pd.DataFrame(inv)
check(
    "Negative closing stock (would mean missing receipts)",
    (fact_inventory.closing_qty < 0).sum(),
    "must be 0",
)
step("T fact_inventory (roll-forward)", len(ops["opening_stock"]), len(fact_inventory), "30 SKUs x 21 months")

# receivables open at each month end
ar = ops["receivables"].copy()
for c in ("invoice_date", "due_date", "paid_date"):
    ar[c] = pd.to_datetime(ar[c])
ar = ar[ar.invoice_no.isin(fact_sales.invoice_no)]  # only the invoices kept after cleaning
ar_rows = []
for m in pd.period_range("2025-01", "2026-09", freq="M"):
    me = m.end_time.normalize()
    open_ = ar[(ar.invoice_date <= me) & (ar.paid_date.isna() | (ar.paid_date > me))]
    days_past_due = (me - open_.due_date).dt.days
    bucket = pd.cut(
        days_past_due, [-10_000, 0, 30, 60, 90, 100_000], labels=["Not due", "1-30", "31-60", "61-90", "90+"]
    )
    g = (
        open_.assign(bucket=bucket.astype(str))
        .groupby(["customer_code", "bucket"])
        .gross_amount.sum()
        .reset_index()
    )
    g["month"] = str(m)
    ar_rows.append(g)
fact_ar_ageing = pd.concat(ar_rows, ignore_index=True)
step("T fact_ar_ageing (open items at each month end)", len(ar), len(fact_ar_ageing))

fact_opex = fin["opex"].copy()
check(
    "Opex rows without actuals (Oct-Dec 2026, future)", fact_opex.actual.isna().sum(), "kept as budget only"
)

# load
db = WH / "navaro.db"
if db.exists():
    db.unlink()
con = sqlite3.connect(db)
dim_channel = pd.DataFrame(
    dict(
        channel=["GDO", "Wholesaler", "E-commerce"],
        channel_it=["GDO (grande distribuzione)", "Grossisti", "E-commerce"],
    )
)
tables = dict(
    dim_product=dim_product,
    dim_customer=dim_customer,
    dim_month=dim_month,
    dim_channel=dim_channel,
    fact_sales=fact_sales,
    fact_budget=fact_budget,
    fact_production=fact_production,
    fact_inventory=fact_inventory,
    fact_ar_ageing=fact_ar_ageing,
    fact_opex=fact_opex,
    quarantine_sales=quarantine,
    etl_dq_log=pd.DataFrame(dq),
)
for name, df in tables.items():
    df.to_sql(name, con, index=False)
step("L load SQLite (12 tables)", sum(len(v) for v in tables.values()), sum(len(v) for v in tables.values()))
con.executescript((ROOT / "src" / "kpi.sql").read_text(encoding="utf-8"))
step("L run src/kpi.sql (views)", 0, 0)

# reconcile
wh_total = con.execute("select sum(revenue) from fact_sales").fetchone()[0]
q_total = quarantine.raw_value.sum()
recon = dict(
    source_raw=round(raw_total, 2),
    duplicates_removed=round(dup_total, 2),
    quarantined=round(q_total, 2),
    warehouse=round(wh_total, 2),
    difference=round(raw_total - dup_total - q_total - wh_total, 2),
)
check(
    "Reconciliation: source = duplicates + quarantine + warehouse (EUR difference)",
    abs(recon["difference"]) > 1,
    f"difference EUR {recon['difference']}",
)
step("R reconcile", 0, 0, json.dumps(recon))

# export for Power BI
pd.DataFrame(dq).to_sql("etl_dq_log", con, index=False, if_exists="replace")
for name in list(tables) + [
    "v_kpi_monthly",
    "v_margin_channel",
    "v_pvm_family_ytd",
    "v_cost_variance_ytd",
    "v_price_volume_ytd",
    "v_ebitda_monthly",
]:
    pd.read_sql(f"select * from {name}", con).to_csv(EXP / f"{name}.csv", index=False)
# no timings, so every run gives the same file
pd.DataFrame(log).drop(columns="seconds").to_csv(EXP / "etl_run_log.csv", index=False)
con.close()
print(pd.DataFrame(log).to_string(index=False))
print(pd.DataFrame(dq).to_string(index=False))
print("RECON", recon, f"| total run time {time.time() - t0:.1f} s")
