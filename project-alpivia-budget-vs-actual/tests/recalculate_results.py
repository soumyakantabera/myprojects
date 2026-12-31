"""Works out the results of the workbook a second time, straight from the source files, and saves them in tests/Expected_Results.xlsx."""

import pandas as pd
import numpy as np
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]  # the project folder
SRC = PKG / "data"
REF = PKG / "data"
IT_MON = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]


def num(s):
    return float(str(s).replace(".", "").replace(",", "."))


def load_gl():
    frames = []
    for f in sorted((SRC / "gl_exports").glob("GL_export_*.csv")):
        if not re.fullmatch(r"GL_export_\d{4}-\d{2}\.csv", f.name):
            continue  # skip copies such as "GL_export_2025-03 (1).csv"
        d = pd.read_csv(f, sep=";", skiprows=2, dtype=str, encoding="cp1252")  # two title lines
        d["month"] = f.stem[-7:]
        frames.append(d)
    g = pd.concat(frames, ignore_index=True)
    g["account"] = g["Conto"].astype(int)
    # "cc5 00" and "CC 800" become CC500 and CC800
    g["cost_centre"] = g["Centro di costo"].str.upper().str.replace(" ", "", regex=False)
    g["saldo"] = g["Saldo"].map(num)  # 1.234,56 becomes 1234.56
    g["actual"] = np.where(g.account < 500000, -g.saldo, g.saldo)  # revenue is negative in the ledger
    return g[["month", "account", "cost_centre", "actual"]]


def load_budget():
    b = pd.read_excel(SRC / "Budget_2025.xlsx", sheet_name="Budget", skiprows=2)
    b = b.melt(
        id_vars=["Conto", "Descrizione conto", "Centro di costo"],
        value_vars=IT_MON,
        var_name="mese",
        value_name="budget",
    )
    b["month"] = "2025-" + b.mese.map({m: f"{i+1:02d}" for i, m in enumerate(IT_MON)})
    return b.rename(columns={"Conto": "account", "Centro di costo": "cost_centre"})[
        ["month", "account", "cost_centre", "budget"]
    ]


acc = pd.read_csv(REF / "accounts_mapping.csv")
cc = pd.read_csv(REF / "cost_centres.csv")
gl, bud = load_gl(), load_budget()
unmapped = sorted(set(gl.account) - set(acc.account))
acc_full = pd.concat(
    [
        acc,
        pd.DataFrame(
            [
                {
                    "account": 620950,
                    "account_name_it": "Fee selezione personale",
                    "account_name_en": "Recruiting fees",
                    "pnl_line": "Other opex",
                    "line_order": 5,
                }
            ]
        ),
    ]
)
fact = gl.merge(bud, on=["month", "account", "cost_centre"], how="outer").fillna(
    {"actual": 0.0, "budget": 0.0}
)
fact = fact.merge(acc_full[["account", "pnl_line"]], on="account", how="left").merge(
    cc[["cost_centre", "business_unit"]], on="cost_centre", how="left"
)
assert fact.pnl_line.notna().all() and fact.business_unit.notna().all()
lines = ["Revenue", "Direct costs", "Personnel", "Other opex", "D&A"]
fy = fact.groupby("pnl_line")[["actual", "budget"]].sum().reindex(lines)


def pnl(df):
    s = df.groupby("pnl_line")[["actual", "budget"]].sum().reindex(lines).fillna(0)
    out = {}
    for k in ("actual", "budget"):
        r, dc, pe, ox, da = (s.loc[l, k] for l in lines)
        out[k] = {
            "Revenue": r,
            "Direct costs": dc,
            "Gross margin": r - dc,
            "Personnel": pe,
            "Other opex": ox,
            "EBITDA": r - dc - pe - ox,
            "D&A": da,
            "EBIT": r - dc - pe - ox - da,
        }
    return pd.DataFrame(out)


P = pnl(fact)
P["variance"] = P.actual - P.budget
P["variance_pct"] = P.variance / P.budget.abs()
# exchange rate effect: the same billing at the ECB rate and at the budget rate
bill = pd.read_csv(SRC / "Billing_by_currency_2025.csv", sep=";", decimal=",")
ecb = pd.read_csv(REF / "ECB_rates_2025.csv")
fx = {(r.CURRENCY, r.TIME_PERIOD): r.OBS_VALUE for r in ecb.itertuples()}
bfx = {"USD": 1.08, "GBP": 0.85, "CHF": 0.95, "EUR": 1.0}
bill["act_rate"] = [1.0 if c == "EUR" else fx[(c, m)] for c, m in zip(bill.contract_currency, bill.month)]
bill["at_actual"] = bill.actual_amount_ccy / bill.act_rate
bill["at_budget_rate"] = bill.actual_amount_ccy / bill.contract_currency.map(bfx)
fx_effect = bill.at_actual.sum() - bill.at_budget_rate.sum()
# billing at ECB rates against revenue in the ledger, month by month
rec = bill.groupby("month").at_actual.sum().round(2) - fact[
    fact.account.isin([410100, 410200, 410300])
].groupby("month").actual.sum().round(2)
fte = pd.read_csv(SRC / "HR_FTE_2025.csv", sep=";", decimal=",")
avg_fte_a, avg_fte_b = (
    fte.groupby("month").fte_actual.sum().mean(),
    fte.groupby("month").fte_budget.sum().mean(),
)
pers_a = fact[fact.account.isin([510100, 510200, 610100, 610200, 610300, 610400])].actual.sum()
pers_b = fact[fact.account.isin([510100, 510200, 610100, 610200, 610300, 610400])].budget.sum()
ccv = (
    fact[(fact.account >= 500000) & (fact.account < 710000)]
    .groupby("cost_centre")[["actual", "budget"]]
    .sum()
)
ccv["var"] = ccv.actual - ccv.budget
ccv["var_pct"] = ccv["var"] / ccv.budget
over = ccv[(ccv.var_pct > 0.05) & (ccv["var"] > 10000)]
# from budget EBITDA to actual EBITDA
rev_vol = (bill.at_budget_rate.sum() + fact[fact.account == 410400].actual.sum()) - P.loc["Revenue", "budget"]
bridge = [
    ("Budget EBITDA", P.loc["EBITDA", "budget"]),
    ("Revenue volume and price (at budget rates)", rev_vol),
    ("FX effect", fx_effect),
    ("Direct costs", -P.loc["Direct costs", "variance"]),
    ("Personnel", -P.loc["Personnel", "variance"]),
    ("Other opex", -P.loc["Other opex", "variance"]),
    ("Actual EBITDA", P.loc["EBITDA", "actual"]),
]
chk = bridge[0][1] + sum(v for _, v in bridge[1:-1]) - bridge[-1][1]
# January to September, to test the month selector
ytd9 = pnl(fact[fact.month <= "2025-09"])
le = fact[fact.month <= "2025-09"].groupby("pnl_line").actual.sum().reindex(lines).fillna(0) + fact[
    fact.month > "2025-09"
].groupby("pnl_line").budget.sum().reindex(lines).fillna(0)
le_ebitda = le["Revenue"] - le["Direct costs"] - le["Personnel"] - le["Other opex"]
K = [
    ("K1 Revenue vs budget", P.loc["Revenue", "actual"], P.loc["Revenue", "budget"]),
    (
        "K2 Gross margin %",
        P.loc["Gross margin", "actual"] / P.loc["Revenue", "actual"],
        P.loc["Gross margin", "budget"] / P.loc["Revenue", "budget"],
    ),
    ("K3 EBITDA", P.loc["EBITDA", "actual"], P.loc["EBITDA", "budget"]),
    (
        "K4 EBITDA margin %",
        P.loc["EBITDA", "actual"] / P.loc["Revenue", "actual"],
        P.loc["EBITDA", "budget"] / P.loc["Revenue", "budget"],
    ),
    ("K5 Personnel cost (all)", pers_a, pers_b),
    ("K6 Other opex", P.loc["Other opex", "actual"], P.loc["Other opex", "budget"]),
    (
        "K7 Revenue per average FTE",
        P.loc["Revenue", "actual"] / avg_fte_a,
        P.loc["Revenue", "budget"] / avg_fte_b,
    ),
    ("K8 Personnel cost per average FTE", pers_a / avg_fte_a, pers_b / avg_fte_b),
    ("K9 Average FTE", avg_fte_a, avg_fte_b),
    ("K10 FX effect on revenue", fx_effect, 0.0),
    (
        "K11 Latest estimate EBITDA at Dec (= actual EBITDA)",
        P.loc["EBITDA", "actual"],
        P.loc["EBITDA", "budget"],
    ),
    ("K11 at Sep: YTD actual + Oct-Dec budget (month selector test)", le_ebitda, P.loc["EBITDA", "budget"]),
    ("K12 Cost centres over budget (>5% and >EUR 10k)", float(len(over)), 0.0),
]
if __name__ == "__main__":
    print(P.round(0).to_string())
    print(
        "\nunmapped:",
        unmapped,
        "| FX effect:",
        round(fx_effect),
        "| revenue rec max abs diff:",
        rec.abs().max(),
        "| bridge check:",
        round(chk, 2),
    )
    print("over budget CCs:", over.index.tolist(), "\n", ccv.round(0).to_string())
    for k in K:
        print(f"{k[0]:62} {k[1]:>14,.3f} {k[2]:>14,.3f}")
    print("GL rows read (no duplicate):", len(gl))
    out = PKG / "tests" / "Expected_Results.xlsx"
    out.parent.mkdir(exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        P.round(2).to_excel(xw, sheet_name="FY_PnL")
        ytd9.round(2).to_excel(xw, sheet_name="YTD_Sep_PnL")
        pd.DataFrame(K, columns=["KPI", "Actual", "Budget"]).round(4).to_excel(
            xw, sheet_name="KPIs_FY", index=False
        )
        pd.DataFrame(bridge, columns=["Step", "EUR"]).round(2).to_excel(
            xw, sheet_name="EBITDA_Bridge", index=False
        )
        ccv.round(2).to_excel(xw, sheet_name="CostCentres_FY")
        fact.groupby(["month", "pnl_line"])[["actual", "budget"]].sum().round(2).to_excel(
            xw, sheet_name="Monthly_by_line"
        )
        pd.DataFrame(
            {
                "check": [
                    "GL rows after dedup",
                    "Unmapped accounts before fix",
                    "Revenue reconciliation max diff (EUR)",
                    "Bridge closes (EUR)",
                ],
                "expected": [len(gl), ", ".join(map(str, unmapped)), float(rec.abs().max()), round(chk, 2)],
            }
        ).to_excel(xw, sheet_name="Checks", index=False)
    print("saved", out)
