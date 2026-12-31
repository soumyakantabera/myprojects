"""Every figure used in the documents, read from the warehouse and the calculated Excel pack.
make_docs.py writes them to reports/docs/key_numbers.md, and src/check_project.py checks the reports against them.
"""

import json
import sqlite3
from pathlib import Path
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YTD, LY = "month BETWEEN '2026-01' AND '2026-09'", "month BETWEEN '2025-01' AND '2025-09'"
Q3 = "month BETWEEN '2026-07' AND '2026-09'"
SLOW = "('P05', 'P16', 'T07')"


def load(root=ROOT):
    con = sqlite3.connect(root / "data" / "warehouse" / "navaro.db")

    def q(s):
        return pd.read_sql(s, con)

    def one(s):
        return con.execute(s).fetchone()[0]

    xl = openpyxl.load_workbook(root / "excel" / "navaro_fpa_pack.xlsx", data_only=True)
    pl = {r[0]: r[1:3] for r in xl["PnL_BvA"].iter_rows(max_row=30, values_only=True) if r[0]}
    if pl["Gross margin %"][1] is None:
        raise SystemExit(
            "The Excel pack has no calculated values. Open it in Excel, save it, then run:  python run_all.py --finish"
        )
    k = q("SELECT * FROM v_kpi_monthly").set_index("month")
    F = {}
    # results
    F["revenue_2025"] = one("SELECT SUM(revenue) FROM fact_sales WHERE month LIKE '2025%'")
    F["revenue_budget"], F["revenue"] = pl["Revenue"]
    F["revenue_gap"] = F["revenue"] - F["revenue_budget"]
    F["cogs_budget"], F["cogs"] = (-v for v in pl["Cost of goods sold at standard"])
    F["opex_budget"], F["opex"] = (-v for v in pl["Operating expenses"])
    F["gm_budget"], F["gm"] = pl["Gross margin"]
    F["gm_pct_budget"], F["gm_pct"] = pl["Gross margin %"]
    F["ebitda_budget"], F["ebitda"] = pl["EBITDA (approx.)"]
    F["ebitda_pct_budget"], F["ebitda_pct"] = pl["EBITDA margin %"]
    F["ebitda_gap"] = F["ebitda"] - F["ebitda_budget"]
    F["eb"] = q(f"SELECT * FROM v_ebitda_monthly WHERE {YTD}").set_index("month")
    F["gm_month"] = k.loc["2026-01":"2026-09", "gross_margin_pct"].to_dict()
    # sales
    pvm = q("SELECT SUM(volume_effect) v, SUM(mix_effect) m, SUM(price_effect) p FROM v_pvm_family_ytd").iloc[
        0
    ]
    F["pvm_volume"], F["pvm_mix"], F["pvm_price"] = pvm.v, pvm.m, pvm.p
    F["product_gap"] = q(
        """SELECT v.sku, p.name, p.type, SUM(actual_revenue - budget_revenue) gap, SUM(volume_effect_on_margin) margin
                            FROM v_price_volume_ytd v JOIN dim_product p USING (sku) GROUP BY v.sku ORDER BY gap"""
    ).set_index("sku")
    slow = F["product_gap"].loc[["P16", "P05", "T07"]]
    F["slow_gap"] = slow.gap.sum()
    F["slow_share"] = F["slow_gap"] / F["revenue_gap"]
    F["other_gap"] = F["revenue_gap"] - F["slow_gap"]
    F["channel"] = q(
        f"""SELECT a.channel, a.r revenue, b.r budget, a.r - b.r gap, l.r last_year, a.r / l.r - 1 growth,
                                1 - a.r / a.lv discount, 1 - l.r / l.lv discount_ly, 1 - a.c / a.r contribution, a.lv list_value
                         FROM (SELECT channel, SUM(revenue) r, SUM(list_value) lv, SUM(std_cogs) c FROM fact_sales WHERE {YTD} GROUP BY 1) a
                         JOIN (SELECT channel, SUM(revenue) r FROM fact_budget WHERE {YTD} GROUP BY 1) b USING (channel)
                         JOIN (SELECT channel, SUM(revenue) r, SUM(list_value) lv FROM fact_sales WHERE {LY} GROUP BY 1) l USING (channel)"""
    ).set_index("channel")
    # EBITDA bridge: discounts, volumes, production, other costs
    pe = q("SELECT channel, SUM(price_effect) v FROM v_price_volume_ytd GROUP BY 1").set_index("channel").v
    F["discounts"] = pe["GDO"]
    F["slow_margin"] = slow.margin.sum()
    F["other_sales"] = F["product_gap"].margin.sum() - F["slow_margin"] + pe.sum() - pe["GDO"]
    F["sales_margin"] = F["discounts"] + F["slow_margin"] + F["other_sales"]
    cv = q(
        f"SELECT SUM(mat_price_var) mp, SUM(mat_usage_var) mu, SUM(lab_rate_var) lr, SUM(lab_eff_var) le, SUM(oh_eff_var) oh FROM fact_production WHERE {YTD}"
    ).iloc[0]
    F["var"] = cv.to_dict()
    F["production"] = cv.sum()
    F["material_price"] = cv.mp
    F["other_production"] = cv.sum() - cv.mp
    F["material_q3"] = one(f"SELECT SUM(mat_price_var) FROM fact_production WHERE {Q3}")
    F["material_rise"] = one(
        f"SELECT SUM(actual_mat_kg * actual_mat_price) / SUM(actual_mat_kg * std_mat_price) - 1 FROM fact_production WHERE {Q3}"
    )
    F["var_month"] = q(
        f"SELECT month, SUM(mat_price_var) mp, SUM(mat_usage_var + lab_rate_var + lab_eff_var + oh_eff_var) other FROM fact_production WHERE {YTD} GROUP BY 1"
    ).set_index("month")
    F["opex_saving"] = F["opex_budget"] - F["opex"]
    # stock
    F["dio"], F["dio_ly"] = k.loc["2026-09", "dio_days"], k.loc["2025-09", "dio_days"]
    F["stock"], F["stock_ly"] = k.loc["2026-09", "inventory_value"], k.loc["2025-09", "inventory_value"]
    F["slow_month"] = q(
        f"""SELECT month, SUM(in_qty) made, SUM(out_qty) sold, SUM(closing_qty) stock_qty, SUM(closing_value) stock, SUM(in_qty * std_cost) cost
                            FROM fact_inventory JOIN dim_product USING (sku) WHERE sku IN {SLOW} GROUP BY 1"""
    ).set_index("month")
    F["slow_stock"], F["slow_stock_ly"] = F["slow_month"].stock["2026-09"], F["slow_month"].stock["2025-09"]
    F["slow_cover"] = F["slow_month"].stock_qty["2026-09"] / F["slow_month"].sold.loc["2026-07":].mean()
    F["slow_cost_sep"] = F["slow_month"].cost["2026-09"]
    F["slow_items"] = q(
        f"""SELECT sku, name, type, s.closing_value stock, m.sold FROM dim_product JOIN fact_inventory s USING (sku)
                            JOIN (SELECT sku, SUM(out_qty) / 3.0 sold FROM fact_inventory WHERE {Q3} GROUP BY 1) m USING (sku)
                            WHERE s.month = '2026-09' AND sku IN {SLOW}"""
    ).set_index("sku")
    # customers
    F["dso"], F["dso_ly"], F["overdue60"] = (
        k.loc["2026-09", "dso_days"],
        k.loc["2025-09", "dso_days"],
        k.loc["2026-09", "overdue_60_pct"],
    )
    F["overdue60_eur"] = one(
        "SELECT SUM(gross_amount) FROM fact_ar_ageing WHERE month = '2026-09' AND bucket IN ('61-90', '90+')"
    )
    # cash
    rows = {r[0]: r for r in xl["Cash_Calendar"].iter_rows(values_only=True) if r[0]}
    F["cash"] = dict(zip(rows["Line"][2:], rows["Closing cash"][2:]))
    F["cash_low_month"] = min(F["cash"], key=F["cash"].get)
    F["cash_low"] = F["cash"][F["cash_low_month"]]
    F["cash_min"] = rows["Minimum cash buffer"][2]
    F["cash_short"] = F["cash_min"] - F["cash_low"]
    i = rows["Line"].index("Dec-26")
    F["dec_salary"], F["dec_vat"], F["dec_loan"] = (
        rows[n][i] for n in ("13th / 14th month", "VAT advance (27 Dec)", "Loan repayment")
    )
    # data quality
    dq = q("SELECT * FROM etl_dq_log").set_index("check")
    F["dq"] = dq
    F["rec"] = json.loads(
        pd.read_csv(root / "data" / "export" / "etl_run_log.csv").query("step == 'R reconcile'").note.iloc[0]
    )
    raw = pd.read_csv(root / "data" / "raw" / "erp_sales.csv", sep=";", dtype=str, keep_default_na=False)
    raw["value"] = raw.qty.astype(int) * raw.net_price.str.replace(",", ".").astype(float)
    dup, exact = raw.duplicated(["invoice_no", "sku"]), raw.drop(columns="value").duplicated()
    y26 = raw.invoice_date.str.contains("2026")
    F["source_rows"] = len(raw)
    F["dup_rows"], F["dup_exact"], F["dup_value"] = int(dup.sum()), int(exact.sum()), raw[dup].value.sum()
    F["dup_missed"], F["dup_value_2026"] = int((dup & ~exact).sum()), raw[dup & y26].value.sum()
    F["quar_rows"], F["quar_value"] = one("SELECT COUNT(*) FROM quarantine_sales"), one(
        "SELECT SUM(raw_value) FROM quarantine_sales"
    )
    F["quar_value_2026"] = one("SELECT SUM(raw_value) FROM quarantine_sales WHERE invoice_date LIKE '2026%'")
    con.close()
    return F
