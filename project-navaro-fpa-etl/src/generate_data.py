"""Creates the source files of Navaro Casa S.r.l., a made-up company, in data/raw.

  erp_sales.csv        invoice lines from January 2025 to September 2026, with the errors that src/etl.py has to clean
  erp_operations.xlsx  products, customers, standard costs, production, purchases and receivables
  finance_budget.xlsx  budget for 2026, one column per month, and operating costs

The seed is fixed, so the files are always the same. Run it with:  python src/generate_data.py
"""

import numpy as np
import pandas as pd
from pathlib import Path

SEED = 2026
rng = np.random.default_rng(SEED)
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

MONTHS = pd.period_range("2025-01", "2026-09", freq="M")  # actuals
BUD_MONTHS = pd.period_range("2026-01", "2026-12", freq="M")  # budget year
SEASON = np.array([0.92, 0.90, 1.00, 1.04, 1.06, 1.03, 0.98, 0.86, 1.02, 1.05, 1.04, 1.10])  # Jan..Dec

# products
families = [
    ("Laundry", 6, 4.2),
    ("Dishwashing", 5, 2.6),
    ("Surface cleaners", 5, 3.1),
    ("Personal care", 4, 5.4),
]
products = []
i = 0
for fam, n, base_price in families:  # 20 produced SKUs
    for k in range(n):
        i += 1
        lp = round(base_price * rng.uniform(0.8, 1.35), 2)
        mat_kg = round(rng.uniform(0.35, 1.1), 3)  # surfactant + chemicals per unit
        pack = round(rng.uniform(0.18, 0.45), 2)  # packaging cost per unit (EUR)
        hrs = round(rng.uniform(0.006, 0.014), 4)  # labour hours per unit
        products.append(
            dict(
                sku=f"P{i:02d}",
                name=f"{fam} item {k+1}",
                family=fam,
                type="Produced",
                list_price_2025=lp,
                std_mat_kg=mat_kg,
                std_mat_price=1.20,
                std_pack=pack,
                std_hours=hrs,
                std_rate=24.0,
                overhead_per_hour=30.0,
                purchase_cost=np.nan,
                base_qty=int(rng.integers(20000, 72000)),
                lead_time_months=0.5,
            )
        )
for k in range(10):  # 10 traded SKUs (accessories)
    lp = round(rng.uniform(1.8, 7.5), 2)
    products.append(
        dict(
            sku=f"T{k+1:02d}",
            name=f"Accessory item {k+1}",
            family="Accessories",
            type="Traded",
            list_price_2025=lp,
            std_mat_kg=np.nan,
            std_mat_price=np.nan,
            std_pack=np.nan,
            std_hours=np.nan,
            std_rate=np.nan,
            overhead_per_hour=np.nan,
            purchase_cost=round(lp * rng.uniform(0.42, 0.55), 2),
            base_qty=int(rng.integers(6000, 32000)),
            lead_time_months=1.5,
        )
    )
prod = pd.DataFrame(products)
p = prod.set_index("sku")
p["std_cost"] = np.where(
    p.type == "Produced",
    p.std_mat_kg * p.std_mat_price + p.std_pack + p.std_hours * (p.std_rate + p.overhead_per_hour),
    p.purchase_cost,
)
prod["std_cost"] = p["std_cost"].round(4).values
# three products sell less in 2026 but are still made at the same rate
SLOW = ["P05", "P16", "T07"]

# customers
CH = {
    "GDO": dict(n=15, disc=0.24, pay=(62, 14), share=0.60),
    "Wholesaler": dict(n=30, disc=0.30, pay=(88, 22), share=0.25),
    "E-commerce": dict(n=3, disc=0.06, pay=(12, 4), share=0.15),
}
cust = []
for ch, c in CH.items():
    w = rng.dirichlet(np.ones(c["n"]) * 1.4)
    for j in range(c["n"]):
        code = {"GDO": "GDO", "Wholesaler": "GRO", "E-commerce": "ECO"}[ch] + f"{j+1:03d}"
        cust.append(
            dict(
                customer_code=code,
                customer_name=f"{ch} customer {j+1:02d} (fictional)",
                channel=ch,
                region=(
                    "Lombardia"
                    if rng.random() < 0.55
                    else rng.choice(["Piemonte", "Veneto", "Emilia-Romagna", "Lazio"])
                ),
                credit_limit=int(round(rng.uniform(40, 400) * (3 if ch == "GDO" else 1), -0) * 1000),
                payment_terms_days=60 if ch != "E-commerce" else 15,
                weight=w[j] * c["share"],
            )
        )
cust = pd.DataFrame(cust)

# sales lines
rows = []
price_increase_2026 = 1.03  # list prices go up 3% in January 2026
for m in MONTHS:
    yr, mo = m.year, m.month
    for _, pr in prod.iterrows():
        trend = 1.0 + (0.04 if yr == 2026 else 0.0)
        if pr.sku in SLOW and yr == 2026:
            trend *= max(0.25, 1 - 0.09 * mo)  # demand fades
        total_q = pr.base_qty * SEASON[mo - 1] * trend * rng.normal(1, 0.06)
        for ch, c in CH.items():
            # online sales grow
            ch_mult = {"GDO": 1.0, "Wholesaler": 1.0, "E-commerce": 1.0 + (0.22 if yr == 2026 else 0)}[ch]
            ccs = cust[cust.channel == ch]
            for _, cu in ccs.iterrows():
                if rng.random() > (0.85 if ch != "Wholesaler" else 0.55):
                    continue
                q = total_q * cu.weight * ch_mult * rng.normal(1, 0.15)
                q = int(max(0, round(q)))
                if q == 0:
                    continue
                lp = pr.list_price_2025 * (price_increase_2026 if yr == 2026 else 1)
                # supermarkets ask for bigger discounts
                disc = c["disc"] + (0.025 if (ch == "GDO" and yr == 2026) else 0) + rng.normal(0, 0.01)
                net = round(lp * (1 - disc), 4)
                day = int(rng.integers(1, 28))
                rows.append(
                    dict(
                        invoice_date=pd.Timestamp(yr, mo, day),
                        customer_code=cu.customer_code,
                        sku=pr.sku,
                        qty=q,
                        list_price=round(lp, 4),
                        net_price=net,
                    )
                )
sales = pd.DataFrame(rows)
# about 1% of the lines come back the month after, as a credit note
ret = sales.sample(frac=0.01, random_state=SEED).copy()
ret["qty"] = -(ret["qty"] * rng.uniform(0.05, 0.2, len(ret))).round().astype(int).clip(lower=1)
ret["invoice_date"] = ret["invoice_date"] + pd.Timedelta(days=20)
ret = ret[ret.invoice_date <= pd.Timestamp("2026-09-30")]
sales = pd.concat([sales, ret]).sort_values("invoice_date").reset_index(drop=True)
sales["invoice_no"] = [f"FT{d.year}-{k:06d}" for k, d in enumerate(sales.invoice_date, 1)]
# FatturaPA document types: TD01 invoice, TD04 credit note
sales["doc_type"] = np.where(sales.qty < 0, "TD04", "TD01")
sales["net_amount"] = (sales.qty * sales.net_price).round(2)

# receivables, one row per invoice
cmap = cust.set_index("customer_code")
ar = sales[sales.qty > 0][["invoice_no", "invoice_date", "customer_code", "net_amount"]].copy()
ar["gross_amount"] = (ar.net_amount * 1.22).round(2)  # VAT 22%
ar["due_date"] = ar.invoice_date + pd.to_timedelta(ar.customer_code.map(cmap.payment_terms_days), unit="D")
mu = ar.customer_code.map(cmap.channel).map({k: v["pay"][0] for k, v in CH.items()})
sd = ar.customer_code.map(cmap.channel).map({k: v["pay"][1] for k, v in CH.items()})
days = np.maximum(5, rng.normal(mu, sd)).round()
late = rng.random(len(ar)) < 0.04  # 4% are paid very late
days = np.where(late, days + rng.integers(60, 150, len(ar)), days)
ar["paid_date"] = ar.invoice_date + pd.to_timedelta(days, unit="D")
ar.loc[ar.paid_date > pd.Timestamp("2026-09-30"), "paid_date"] = pd.NaT  # still open at 30 Sep 2026

# production and purchases (monthly)
mq = sales.assign(month=sales.invoice_date.dt.to_period("M")).groupby(["sku", "month"]).qty.sum()
prod_rows, purch_rows = [], []
for m in MONTHS:
    for _, pr in prod.iterrows():
        demand = mq.get((pr.sku, m), 0)
        build = demand * rng.normal(1.02, 0.05)
        if pr.sku in SLOW and m.year == 2026:
            # still produced at the old rate, which is the planning mistake
            build = pr.base_qty * SEASON[m.month - 1] * 0.95
        build = int(max(0, round(build)))
        if pr.type == "Produced":
            # supplier price rise July 2026
            surf_price = 1.20 * (1.0 if m < pd.Period("2026-07", "M") else 1.14) * rng.normal(1, 0.01)
            aq = build * pr.std_mat_kg * rng.normal(1.015, 0.01)  # a little more material than the standard
            ah = build * pr.std_hours * rng.normal(1.03, 0.03)  # more hours than the standard
            prod_rows.append(
                dict(
                    month=str(m),
                    sku=pr.sku,
                    qty_produced=build,
                    actual_mat_kg=round(aq, 2),
                    actual_mat_price=round(surf_price, 4),
                    actual_pack_cost=round(build * pr.std_pack, 2),
                    actual_hours=round(ah, 2),
                    actual_rate=round(24.0 * (1.0 if m.year == 2025 else 1.025), 2),
                )
            )
        else:
            purch_rows.append(
                dict(
                    month=str(m),
                    sku=pr.sku,
                    qty_received=build,
                    unit_cost=round(pr.purchase_cost * rng.normal(1.0, 0.02), 4),
                )
            )
production, purchases = pd.DataFrame(prod_rows), pd.DataFrame(purch_rows)
opening_stock = pd.DataFrame(
    dict(sku=prod.sku, opening_qty_2025_01=(prod.base_qty * 1.4).round().astype(int))
)

# budget 2026, with one column per month
b25 = (
    sales[sales.invoice_date.dt.year == 2025]
    .merge(cust[["customer_code", "channel"]])
    .groupby(["sku", "channel"])
    .agg(q=("qty", "sum"), r=("net_amount", "sum"))
    .reset_index()
)
bud_rows = []
for _, r in b25.iterrows():
    pr = p.loc[r.sku]
    q_year = r.q * (1.05 if r.channel != "E-commerce" else 1.15)
    bprice = pr.list_price_2025 * price_increase_2026 * (1 - CH[r.channel]["disc"])
    row = dict(sku=r.sku, channel=r.channel, measure="Qty")
    rowp = dict(sku=r.sku, channel=r.channel, measure="Net price")
    for m in BUD_MONTHS:
        row[m.strftime("%b-%y")] = int(round(q_year * SEASON[m.month - 1] / SEASON.sum()))
        rowp[m.strftime("%b-%y")] = round(bprice, 4)
    bud_rows += [row, rowp]
budget_wide = pd.DataFrame(bud_rows)

ccs = {"Sales": 230_000, "Marketing": 140_000, "Logistics": 290_000, "G&A": 260_000}
opex = []
for m in pd.period_range("2025-01", "2026-12", freq="M"):
    for cc, base in ccs.items():
        bud = base * (1.03 if m.year == 2026 else 1.0) * (1.25 if m.month == 12 else 1.0)
        act = (
            bud * rng.normal(1.02 if cc in ("Logistics",) else 0.99, 0.04)
            if m <= pd.Period("2026-09", "M")
            else np.nan
        )
        opex.append(
            dict(
                month=str(m),
                cost_centre=cc,
                budget=round(bud, 2) if m.year == 2026 else np.nan,
                actual=round(act, 2) if act == act else np.nan,
            )
        )
opex = pd.DataFrame(opex)

# errors that src/etl.py has to clean
messy = sales.copy()
dup = messy.sample(frac=0.005, random_state=1)  # 0.5% duplicated lines (double export)
messy = pd.concat([messy, dup]).sort_index(kind="stable").reset_index(drop=True)
idx = messy.sample(frac=0.25, random_state=2).index  # 25% dates exported as dd/mm/yyyy
messy["invoice_date"] = messy.invoice_date.dt.strftime("%Y-%m-%d")
messy.loc[idx, "invoice_date"] = pd.to_datetime(messy.loc[idx, "invoice_date"]).dt.strftime("%d/%m/%Y")
idx = messy.sample(frac=0.004, random_state=3).index  # customer codes with spaces and small letters
messy.loc[idx, "customer_code"] = " " + messy.loc[idx, "customer_code"].str.lower() + " "
idx = messy.sample(frac=0.002, random_state=4).index  # lines without a product code
messy.loc[idx, "sku"] = ""
idx = messy.sample(frac=0.10, random_state=5).index  # decimal commas, as in an Italian export
messy["net_price"] = messy.net_price.map(lambda v: f"{v:.4f}")
messy.loc[idx, "net_price"] = messy.loc[idx, "net_price"].str.replace(".", ",", regex=False)
messy = messy[
    ["invoice_no", "doc_type", "invoice_date", "customer_code", "sku", "qty", "list_price", "net_price"]
]
messy.to_csv(RAW / "erp_sales.csv", index=False, sep=";")  # Excel in Italian uses semicolons

with pd.ExcelWriter(RAW / "erp_operations.xlsx") as xw:
    prod.drop(columns=["base_qty"]).to_excel(xw, sheet_name="products", index=False)
    cust.drop(columns=["weight"]).to_excel(xw, sheet_name="customers", index=False)
    production.to_excel(xw, sheet_name="production", index=False)
    purchases.to_excel(xw, sheet_name="purchases", index=False)
    opening_stock.to_excel(xw, sheet_name="opening_stock", index=False)
    ar.to_excel(xw, sheet_name="receivables", index=False)
with pd.ExcelWriter(RAW / "finance_budget.xlsx") as xw:
    budget_wide.to_excel(xw, sheet_name="budget_2026", index=False)
    opex.to_excel(xw, sheet_name="opex", index=False)

print(
    f"sales lines {len(sales):,} (+{len(dup)} duplicates injected) | customers {len(cust)} | SKUs {len(prod)} | "
    f"production rows {len(production)} | budget rows {len(budget_wide)} | AR items {len(ar):,}"
)
