"""Creates the source files of Alpivia Digital Services S.r.l., a made-up company: ledger, budget, billing and headcount for 2025.
The exchange rates are real (ECB, data/ECB_rates_2025.csv).

Run it with:  python tests/generate_data.py
"""

import numpy as np
import pandas as pd
from pathlib import Path

SEED = 2025
rng = np.random.default_rng(SEED)
# the project folder; the seed is fixed, so data/ always comes out the same
PKG = Path(__file__).resolve().parents[1]
SRC = PKG / "data"
GL = SRC / "gl_exports"
REF = PKG / "data"
for p in (GL, REF):
    p.mkdir(parents=True, exist_ok=True)
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)]
IT_MON = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
season = np.array([0.95, 0.98, 1.04, 1.00, 1.03, 1.02, 0.97, 0.62, 1.02, 1.07, 1.08, 0.92])  # August shutdown

# FX: real ECB monthly averages (units of currency per EUR); budget planning rates set in autumn 2024
ecb = pd.read_csv(PKG / "data" / "ECB_rates_2025.csv")[["CURRENCY", "TIME_PERIOD", "OBS_VALUE"]]
FX = {(r.CURRENCY, r.TIME_PERIOD): r.OBS_VALUE for r in ecb.itertuples()}
BUD_FX = {"USD": 1.08, "GBP": 0.85, "CHF": 0.95, "EUR": 1.0}
ecb.to_csv(REF / "ECB_rates_2025.csv", index=False)

# master data
CC = pd.DataFrame(
    [
        ("CC100", "Consulting delivery", "Consulting", "Delivery"),
        ("CC200", "Managed services operations", "Managed Services", "Delivery"),
        ("CC300", "Software and R&D", "Software", "Delivery"),
        ("CC400", "Cloud and hosting", "Shared", "Delivery"),
        ("CC500", "Sales and marketing", "Shared", "Commercial"),
        ("CC600", "Finance and administration", "Shared", "G&A"),
        ("CC700", "People and HR", "Shared", "G&A"),
        ("CC800", "Internal IT", "Shared", "G&A"),
    ],
    columns=["cost_centre", "cc_name", "business_unit", "function"],
)
ACC = pd.DataFrame(
    [
        (410100, "Ricavi consulenza", "Consulting fees", "Revenue", 1),
        (410200, "Ricavi servizi gestiti", "Managed services fees", "Revenue", 1),
        (410300, "Ricavi abbonamenti software", "Subscription revenue", "Revenue", 1),
        (410400, "Altri ricavi", "Other revenue", "Revenue", 1),
        (510100, "Salari personale delivery", "Delivery salaries", "Direct costs", 2),
        (510200, "Contributi personale delivery", "Delivery social charges", "Direct costs", 2),
        (510300, "Subappalti e consulenti esterni", "Subcontractors", "Direct costs", 2),
        (510400, "Hosting cloud", "Cloud hosting", "Direct costs", 2),
        (510500, "Licenze software rivendute", "Resold software licences", "Direct costs", 2),
        (610100, "Salari personale indiretto", "Indirect salaries", "Personnel", 4),
        (610200, "Contributi personale indiretto", "Indirect social charges", "Personnel", 4),
        (610300, "Accantonamento TFR", "TFR accrual", "Personnel", 4),
        (610400, "Rateo 13a e 14a", "13th and 14th month accrual", "Personnel", 4),
        (620100, "Affitti", "Rent", "Other opex", 5),
        (620200, "Utenze", "Utilities", "Other opex", 5),
        (620300, "Viaggi e trasferte", "Travel", "Other opex", 5),
        (620400, "Marketing ed eventi", "Marketing and events", "Other opex", 5),
        (620500, "Consulenze professionali", "Professional fees", "Other opex", 5),
        (620600, "Formazione", "Training", "Other opex", 5),
        (620700, "Software e IT interni", "Internal software and IT", "Other opex", 5),
        (620800, "Assicurazioni", "Insurance", "Other opex", 5),
        (620900, "Altri costi operativi", "Other operating costs", "Other opex", 5),
        (710100, "Ammortamenti materiali", "Depreciation", "D&A", 7),
        (710200, "Ammortamenti immateriali", "Amortisation", "D&A", 7),
    ],
    columns=["account", "account_name_it", "account_name_en", "pnl_line", "line_order"],
)
# used from June and left out of the mapping on purpose
NEW_ACC = (
    620950,
    "Fee selezione personale",
    "Recruiting fees",
)

# billing (revenue by contract currency) - actual and budget
clients = [
    ("Consulting", "Northwind Retail Inc.", "USD"),
    ("Consulting", "Halden Insurance plc", "GBP"),
    ("Consulting", "Banca Fittizia del Nord", "EUR"),
    ("Consulting", "Polaris Energia", "EUR"),
    ("Managed Services", "Gruppo Ortensia", "EUR"),
    ("Managed Services", "Sanita Lombarda (fictional)", "EUR"),
    ("Managed Services", "Lakeview Logistics Inc.", "USD"),
    ("Software", "SaaS customers Italy", "EUR"),
    ("Software", "SaaS customers Switzerland", "CHF"),
]
bud_eur_year = {
    "Northwind Retail Inc.": 2.30e6,
    "Halden Insurance plc": 1.10e6,
    "Banca Fittizia del Nord": 1.90e6,
    "Polaris Energia": 1.20e6,
    "Gruppo Ortensia": 2.60e6,
    "Sanita Lombarda (fictional)": 1.80e6,
    "Lakeview Logistics Inc.": 0.95e6,
    "SaaS customers Italy": 3.10e6,
    "SaaS customers Switzerland": 0.85e6,
}
bud_eur_year = {k: v * 1.15 for k, v in bud_eur_year.items()}  # gives a budget EBITDA margin of about 15%
flat = {"Managed Services", "Software"}
rows = []
for bu, cl, ccy in clients:
    w = np.ones(12) if bu in flat else season
    w = w / w.sum()
    for i, m in enumerate(MONTHS):
        bud_eur = bud_eur_year[cl] * w[i]
        bud_ccy = bud_eur * BUD_FX[ccy]
        drift = 1.0
        if cl == "Northwind Retail Inc.":
            drift = 1.0 if i < 6 else 0.55  # US client pauses projects in H2
        if cl == "Polaris Energia":
            drift = 0.92
        if bu == "Software":
            drift = 1.0 + 0.012 * i  # subscriptions grow through the year
        if cl == "Lakeview Logistics Inc.":
            drift = 1.03
        act_ccy = round(bud_ccy * drift * rng.normal(1.0, 0.025), 2)
        rows.append((m, bu, cl, ccy, round(bud_ccy, 2), act_ccy))
bill = pd.DataFrame(
    rows,
    columns=[
        "month",
        "business_unit",
        "client",
        "contract_currency",
        "budget_amount_ccy",
        "actual_amount_ccy",
    ],
)
bill["actual_rate"] = [1.0 if c == "EUR" else FX[(c, m)] for c, m in zip(bill.contract_currency, bill.month)]
bill["budget_rate"] = bill.contract_currency.map(BUD_FX)
bill["actual_eur"] = (bill.actual_amount_ccy / bill.actual_rate).round(2)
bill["budget_eur"] = (bill.budget_amount_ccy / bill.budget_rate).round(2)
rev_acc = {
    "Consulting": (410100, "CC100"),
    "Managed Services": (410200, "CC200"),
    "Software": (410300, "CC300"),
}

# FTE (actual vs plan): hiring delays in delivery
fte_plan = {
    "CC100": (62, 70),
    "CC200": (34, 36),
    "CC300": (24, 28),
    "CC400": (6, 6),
    "CC500": (10, 11),
    "CC600": (7, 7),
    "CC700": (4, 4),
    "CC800": (5, 5),
}
fte_rows = []
for cc, (start, end) in fte_plan.items():
    plan = np.linspace(start, end, 12)
    for i, m in enumerate(MONTHS):
        lag = 0.0 if cc in ("CC400", "CC600", "CC700", "CC800") else min(i, 7) * 0.55
        act = (
            max(start - 1, plan[i] - lag + rng.normal(0, 0.3))
            if cc in ("CC100", "CC200", "CC300", "CC500")
            else plan[i]
        )
        fte_rows.append((m, cc, round(act, 1), round(plan[i], 1)))
fte = pd.DataFrame(fte_rows, columns=["month", "cost_centre", "fte_actual", "fte_budget"])

# costs per FTE and other drivers (monthly EUR)
sal = {"Delivery": 3650, "Commercial": 3900, "G&A": 3300}
func = CC.set_index("cost_centre")["function"].to_dict()


def personnel(fte_val, cc, i, actual):
    # 2% pay rise from July (CCNL), not budgeted
    base = fte_val * sal[func[cc]] * (1.0 + (0.02 if actual and i >= 6 else 0.0))
    return {"sal": base, "soc": base * 0.30, "tfr": base * 0.0691, "rateo": base * 0.167}


other_budget = {  # account: (cost centre, monthly EUR)
    510400: ("CC400", 95000),
    510500: ("CC300", 38000),
    620100: ("CC600", 72000),
    620200: ("CC600", 11000),
    620300: ("CC500", 19000),
    620400: ("CC500", 26000),
    620500: ("CC600", 15000),
    620600: ("CC700", 9000),
    620700: ("CC800", 31000),
    620800: ("CC600", 6000),
    620900: ("CC600", 7000),
    710100: ("CC600", 42000),
    710200: ("CC300", 38000),
}
gl, bud = [], []
for i, m in enumerate(MONTHS):
    b = bill[bill.month == m]
    for bu, (acc, cc) in rev_acc.items():
        gl.append((m, acc, cc, round(b[b.business_unit == bu].actual_eur.sum(), 2)))
        bud.append((m, acc, cc, round(b[b.business_unit == bu].budget_eur.sum(), 2)))
    gl.append((m, 410400, "CC600", round(rng.uniform(3000, 9000), 2)))
    bud.append((m, 410400, "CC600", 5000.0))
    for cc in CC.cost_centre:
        fa = fte[(fte.month == m) & (fte.cost_centre == cc)].iloc[0]
        pa, pb = personnel(fa.fte_actual, cc, i, True), personnel(fa.fte_budget, cc, i, False)
        accs = (510100, 510200) if func[cc] == "Delivery" else (610100, 610200)
        gl += [
            (m, accs[0], cc, round(pa["sal"], 2)),
            (m, accs[1], cc, round(pa["soc"], 2)),
            (m, 610300, cc, round(pa["tfr"], 2)),
            (m, 610400, cc, round(pa["rateo"], 2)),
        ]
        bud += [
            (m, accs[0], cc, round(pb["sal"], 2)),
            (m, accs[1], cc, round(pb["soc"], 2)),
            (m, 610300, cc, round(pb["tfr"], 2)),
            (m, 610400, cc, round(pb["rateo"], 2)),
        ]
    # subcontractors cost more than planned, because they cover the late hires
    sub_b = 70000 * season[i] / season.mean()
    sub_a = sub_b * (1.0 + 0.10 + 0.09 * min(i, 8)) * rng.normal(1, 0.04)
    gl.append((m, 510300, "CC100", round(sub_a, 2)))
    bud.append((m, 510300, "CC100", round(sub_b, 2)))
    for acc, (cc, mb) in other_budget.items():
        a = mb * rng.normal(1.0, 0.04)
        if acc == 510400:
            a = mb * (1.0 + 0.015 * i) * rng.normal(1, 0.02)  # cloud usage grows
        if acc == 620400 and m in ("2025-05", "2025-10"):
            a = mb * 2.6  # two trade fairs, budget spread evenly
        if acc == 620300:
            a = mb * (0.85 if i >= 6 else 1.0) * rng.normal(1, 0.05)  # travel cut in H2
        gl.append((m, acc, cc, round(a, 2)))
        bud.append((m, acc, cc, float(mb)))
    if i >= 5:
        gl.append((m, NEW_ACC[0], "CC700", round(rng.uniform(6000, 14000), 2)))  # new account, unmapped
gl = pd.DataFrame(gl, columns=["month", "account", "cost_centre", "amount_eur"])
bud = pd.DataFrame(bud, columns=["month", "account", "cost_centre", "amount_eur"])
# rent is a fixed contract: the same amount every month. The difference goes to professional fees (same line, same cost centre), so no total moves
for m in MONTHS:
    rent = (gl.month == m) & (gl.account == 620100)
    fees = (gl.month == m) & (gl.account == 620500)
    diff = round(gl.loc[rent, "amount_eur"].iloc[0] - 72000.0, 2)
    gl.loc[rent, "amount_eur"] = 72000.0
    gl.loc[fees, "amount_eur"] = (gl.loc[fees, "amount_eur"] + diff).round(2)
names = dict(zip(ACC.account, ACC.account_name_it))
names[NEW_ACC[0]] = NEW_ACC[1]


# write the 12 ERP trial-balance exports (Italian format, credit balances negative, 2 title lines)
def it_num(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


ctrl = []
for i, m in enumerate(MONTHS):
    g = gl[gl.month == m].copy()
    g["saldo"] = np.where(g.account < 500000, -g.amount_eur, g.amount_eur)  # revenue is negative
    g["dare"] = np.where(g.saldo > 0, g.saldo, 0.0)
    g["avere"] = np.where(g.saldo < 0, -g.saldo, 0.0)
    cc_out = g.cost_centre.copy()
    if m in ("2025-04", "2025-09"):  # cost centres written in different ways in two months
        cc_out = cc_out.str.replace("CC5", "cc5 ", regex=False).str.replace("CC8", "CC 8", regex=False)
    lines = [
        f"Alpivia Digital Services S.r.l. - Estrazione saldi contabili",
        f"Periodo: {IT_MON[i]} 2025 - Utente: contabilita",
    ]
    cols = ["Periodo", "Conto", "Descrizione conto", "Centro di costo", "Dare", "Avere", "Saldo"]
    if m == "2025-10":
        # column order changed after an ERP update
        cols = [
            "Conto",
            "Descrizione conto",
            "Periodo",
            "Centro di costo",
            "Dare",
            "Avere",
            "Saldo",
        ]
    lines.append(";".join(cols))
    for r, c in zip(g.itertuples(), cc_out):
        rec = {
            "Periodo": f"{IT_MON[i]}-2025",
            "Conto": str(r.account),
            "Descrizione conto": names[r.account],
            "Centro di costo": c,
            "Dare": it_num(r.dare),
            "Avere": it_num(r.avere),
            "Saldo": it_num(r.saldo),
        }
        lines.append(";".join(rec[k] for k in cols))
    txt = "\r\n".join(lines) + "\r\n"
    (GL / f"GL_export_{m}.csv").write_bytes(txt.encode("cp1252"))
    if m == "2025-03":
        (GL / f"GL_export_{m} (1).csv").write_bytes(txt.encode("cp1252"))  # a second copy of the March file
    ctrl.append((m, len(g), round(g.dare.sum(), 2), round(g.avere.sum(), 2)))
pd.DataFrame(ctrl, columns=["month", "row_count", "total_dare", "total_avere"]).to_csv(
    SRC / "ERP_control_totals_2025.csv", index=False, sep=";", decimal=","
)

# budget workbook: wide, Italian month names, by account x cost centre
bw = bud.pivot_table(
    index=["account", "cost_centre"], columns="month", values="amount_eur", aggfunc="sum"
).reset_index()
bw.columns = ["Conto", "Centro di costo"] + IT_MON
bw.insert(1, "Descrizione conto", bw.Conto.map(names))
with pd.ExcelWriter(SRC / "Budget_2025.xlsx", engine="openpyxl") as xw:
    bw.to_excel(xw, sheet_name="Budget", index=False, startrow=2)
    ws = xw.sheets["Budget"]
    ws["A1"] = "Budget 2025 approvato dal CdA (EUR) - valori positivi per ricavi e costi"
    ws["A2"] = "Tassi di cambio di budget: USD 1,08 GBP 0,85 CHF 0,95 per EUR"
fte.to_csv(SRC / "HR_FTE_2025.csv", index=False, sep=";", decimal=",")
bill[
    ["month", "business_unit", "client", "contract_currency", "budget_amount_ccy", "actual_amount_ccy"]
].to_csv(SRC / "Billing_by_currency_2025.csv", index=False, sep=";", decimal=",")
CC.to_csv(REF / "cost_centres.csv", index=False)
ACC.to_csv(REF / "accounts_mapping.csv", index=False)
# transactions behind the balances: invoices, payroll postings and credit notes. Each month, account and cost centre adds up to the ledger to the cent
rt = np.random.default_rng(41)
SAAS = {
    "SaaS customers Italy": [f"Software customer IT-{k:02d}" for k in range(1, 61)],
    "SaaS customers Switzerland": [f"Software customer CH-{k:02d}" for k in range(1, 16)],
}
SUPPLIERS = {
    510300: [f"Subcontractor {k:02d}" for k in range(1, 13)],
    510400: ["Cloud provider A", "Cloud provider B"],
    510500: ["Licence vendor A", "Licence vendor B", "Licence vendor C"],
    620100: ["Office landlord"],
    620200: ["Electricity supplier", "Gas supplier", "Telecom supplier", "Water supplier"],
    620300: [f"Expense claim {k:02d}" for k in range(1, 26)],
    620400: ["Media agency", "Event organiser", "Print shop", "Web agency"],
    620500: ["Law firm", "Tax adviser", "Auditor", "Notary"],
    620600: ["Training provider A", "Training provider B"],
    620700: ["Software vendor A", "Software vendor B", "Software vendor C", "Hardware shop"],
    620800: ["Insurance broker"],
    620900: ["Cleaning company", "Courier", "Office supplies", "Bank charges"],
    620950: ["Recruiter A", "Recruiter B"],
    410400: ["Sundry customers"],
}
LINES = {
    510300: 22,
    510400: 4,
    510500: 6,
    620100: 1,
    620200: 5,
    620300: 45,
    620400: 9,
    620500: 6,
    620600: 4,
    620700: 12,
    620800: 1,
    620900: 14,
    620950: 2,
    410400: 3,
}


def split(total, n, credit=False):
    """n amounts that add up to total; with credit=True one of them is a credit note."""
    if n == 1:
        return [round(total, 2)]
    w = rt.lognormal(0, 0.55, n)
    x = np.round(total * w / w.sum(), 2)
    if credit:
        k = int(x.argmin())
        x[k] = -x[k]
    j = int(x.argmax())
    x[j] = round(x[j] + total - x.sum(), 2)
    return [round(float(v), 2) for v in x]


tr = []
num_ = {"FT": 0, "FA": 0, "PN": 0}


def post(m, acc, cc, kind, who, amount):
    pre = {
        "Sales invoice": "FT",
        "Sales credit note": "FT",
        "Supplier invoice": "FA",
        "Supplier credit note": "FA",
    }.get(kind, "PN")
    num_[pre] += 1
    last = pd.Period(m).days_in_month
    day = last if pre == "PN" else int(rt.integers(1, last + 1))
    tr.append((f"{m}-{day:02d}", f"{pre}-2025-{num_[pre]:05d}", kind, who, acc, cc, amount))


for i, m in enumerate(MONTHS):
    for g_ in gl[gl.month == m].itertuples():
        a, cc, tot = g_.account, g_.cost_centre, g_.amount_eur
        if a in (410100, 410200, 410300):
            bu = {410100: "Consulting", 410200: "Managed Services", 410300: "Software"}[a]
            b_ = bill[(bill.month == m) & (bill.business_unit == bu)]
            parts = []
            for c_ in b_.itertuples():
                names_ = SAAS.get(c_.client, [c_.client] * (3 if bu == "Consulting" else 2))
                parts += list(
                    zip(
                        names_,
                        split(c_.actual_eur, len(names_), credit=(bu == "Consulting" and rt.random() < 0.15)),
                    )
                )
            parts[0] = (parts[0][0], round(parts[0][1] + tot - sum(p[1] for p in parts), 2))
            for who, v in parts:
                post(m, a, cc, "Sales invoice" if v >= 0 else "Sales credit note", who, v)
        elif a in SUPPLIERS:
            for v in split(tot, LINES[a], credit=(LINES[a] >= 5 and rt.random() < 0.2)):
                who = SUPPLIERS[a][int(rt.integers(0, len(SUPPLIERS[a])))]
                kind = (
                    ("Sales invoice" if v >= 0 else "Sales credit note")
                    if a == 410400
                    else (
                        "Expense claim"
                        if a == 620300 and v >= 0
                        else "Supplier invoice" if v >= 0 else "Supplier credit note"
                    )
                )
                post(m, a, cc, kind, who, v)
        elif a >= 710000:
            for v in split(tot, 3):
                post(m, a, cc, "Depreciation", "Asset register", v)
        else:  # payroll: basic pay, overtime and allowances by cost centre
            for v in split(tot, 3):
                post(m, a, cc, "Payroll posting", "Payroll", v)
tr = pd.DataFrame(
    tr, columns=["date", "document", "type", "counterparty", "account", "cost_centre", "amount_eur"]
).sort_values(["date", "document"])
tr.to_csv(SRC / "GL_transactions_2025.csv", index=False, sep=";", decimal=",")
print("GL rows", len(gl), "| budget rows", len(bud), "| files", len(list(GL.glob("*.csv"))))
