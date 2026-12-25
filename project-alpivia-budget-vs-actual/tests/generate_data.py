"""Alpivia Digital Services S.r.l. (FICTIONAL company, synthetic data) - FY2025 budget vs actual source files.
Real input: ECB monthly exchange rates 2025 (raw/ecb_exr_2025.csv). Everything else is generated with a fixed seed.
Run: python generate_data.py  -> writes the package's data/ folder."""
import numpy as np, pandas as pd, json
from pathlib import Path
SEED = 2025
rng = np.random.default_rng(SEED)
PKG = Path(__file__).resolve().parents[1]   # the package folder: rebuilds data/ exactly (same seed)
ROOT = PKG
SRC = PKG / "data" / "source"; GL = SRC / "gl_exports"; REF = PKG / "data" / "reference"
for p in (GL, REF): p.mkdir(parents=True, exist_ok=True)
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)]
IT_MON = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
season = np.array([0.95, 0.98, 1.04, 1.00, 1.03, 1.02, 0.97, 0.62, 1.02, 1.07, 1.08, 0.92])  # August shutdown

# ---- FX: real ECB monthly averages (units of currency per EUR); budget planning rates set in autumn 2024
ecb = pd.read_csv(PKG / "data" / "reference" / "ecb_exr_2025_cached.csv")[["CURRENCY", "TIME_PERIOD", "OBS_VALUE"]]
FX = {(r.CURRENCY, r.TIME_PERIOD): r.OBS_VALUE for r in ecb.itertuples()}
BUD_FX = {"USD": 1.08, "GBP": 0.85, "CHF": 0.95, "EUR": 1.0}
ecb.to_csv(REF / "ecb_exr_2025_cached.csv", index=False)

# ---- master data
CC = pd.DataFrame([
    ("CC100", "Consulting delivery", "Consulting", "Delivery"), ("CC200", "Managed services operations", "Managed Services", "Delivery"),
    ("CC300", "Software and R&D", "Software", "Delivery"), ("CC400", "Cloud and hosting", "Shared", "Delivery"),
    ("CC500", "Sales and marketing", "Shared", "Commercial"), ("CC600", "Finance and administration", "Shared", "G&A"),
    ("CC700", "People and HR", "Shared", "G&A"), ("CC800", "Internal IT", "Shared", "G&A")], columns=["cost_centre", "cc_name", "business_unit", "function"])
ACC = pd.DataFrame([
    (410100, "Ricavi consulenza", "Consulting fees", "Revenue", 1), (410200, "Ricavi servizi gestiti", "Managed services fees", "Revenue", 1),
    (410300, "Ricavi abbonamenti software", "Subscription revenue", "Revenue", 1), (410400, "Altri ricavi", "Other revenue", "Revenue", 1),
    (510100, "Salari personale delivery", "Delivery salaries", "Direct costs", 2), (510200, "Contributi personale delivery", "Delivery social charges", "Direct costs", 2),
    (510300, "Subappalti e consulenti esterni", "Subcontractors", "Direct costs", 2), (510400, "Hosting cloud", "Cloud hosting", "Direct costs", 2),
    (510500, "Licenze software rivendute", "Resold software licences", "Direct costs", 2),
    (610100, "Salari personale indiretto", "Indirect salaries", "Personnel", 4), (610200, "Contributi personale indiretto", "Indirect social charges", "Personnel", 4),
    (610300, "Accantonamento TFR", "TFR accrual", "Personnel", 4), (610400, "Rateo 13a e 14a", "13th and 14th month accrual", "Personnel", 4),
    (620100, "Affitti", "Rent", "Other opex", 5), (620200, "Utenze", "Utilities", "Other opex", 5), (620300, "Viaggi e trasferte", "Travel", "Other opex", 5),
    (620400, "Marketing ed eventi", "Marketing and events", "Other opex", 5), (620500, "Consulenze professionali", "Professional fees", "Other opex", 5),
    (620600, "Formazione", "Training", "Other opex", 5), (620700, "Software e IT interni", "Internal software and IT", "Other opex", 5),
    (620800, "Assicurazioni", "Insurance", "Other opex", 5), (620900, "Altri costi operativi", "Other operating costs", "Other opex", 5),
    (710100, "Ammortamenti materiali", "Depreciation", "D&A", 7), (710200, "Ammortamenti immateriali", "Amortisation", "D&A", 7)],
    columns=["account", "account_name_it", "account_name_en", "pnl_line", "line_order"])
NEW_ACC = (620950, "Fee selezione personale", "Recruiting fees")  # appears in the GL from June: NOT in the mapping on purpose

# ---- billing (revenue by contract currency) - actual and budget
clients = [("Consulting", "Northwind Retail Inc.", "USD"), ("Consulting", "Halden Insurance plc", "GBP"), ("Consulting", "Banca Fittizia del Nord", "EUR"),
           ("Consulting", "Polaris Energia", "EUR"), ("Managed Services", "Gruppo Ortensia", "EUR"), ("Managed Services", "Sanita Lombarda (fictional)", "EUR"),
           ("Managed Services", "Lakeview Logistics Inc.", "USD"), ("Software", "SaaS customers Italy", "EUR"), ("Software", "SaaS customers Switzerland", "CHF")]
bud_eur_year = {"Northwind Retail Inc.": 2.30e6, "Halden Insurance plc": 1.10e6, "Banca Fittizia del Nord": 1.90e6, "Polaris Energia": 1.20e6,
                "Gruppo Ortensia": 2.60e6, "Sanita Lombarda (fictional)": 1.80e6, "Lakeview Logistics Inc.": 0.95e6, "SaaS customers Italy": 3.10e6, "SaaS customers Switzerland": 0.85e6}
bud_eur_year = {k: v * 1.15 for k, v in bud_eur_year.items()}   # sized for a ~15% budget EBITDA margin
flat = {"Managed Services", "Software"}
rows = []
for bu, cl, ccy in clients:
    w = np.ones(12) if bu in flat else season
    w = w / w.sum()
    for i, m in enumerate(MONTHS):
        bud_eur = bud_eur_year[cl] * w[i]
        bud_ccy = bud_eur * BUD_FX[ccy]
        drift = 1.0
        if cl == "Northwind Retail Inc.": drift = 1.0 if i < 6 else 0.55          # US client pauses projects in H2
        if cl == "Polaris Energia": drift = 0.92
        if bu == "Software": drift = 1.0 + 0.012 * i                               # subscriptions grow through the year
        if cl == "Lakeview Logistics Inc.": drift = 1.03
        act_ccy = round(bud_ccy * drift * rng.normal(1.0, 0.025), 2)
        rows.append((m, bu, cl, ccy, round(bud_ccy, 2), act_ccy))
bill = pd.DataFrame(rows, columns=["month", "business_unit", "client", "contract_currency", "budget_amount_ccy", "actual_amount_ccy"])
bill["actual_rate"] = [1.0 if c == "EUR" else FX[(c, m)] for c, m in zip(bill.contract_currency, bill.month)]
bill["budget_rate"] = bill.contract_currency.map(BUD_FX)
bill["actual_eur"] = (bill.actual_amount_ccy / bill.actual_rate).round(2)
bill["budget_eur"] = (bill.budget_amount_ccy / bill.budget_rate).round(2)
rev_acc = {"Consulting": (410100, "CC100"), "Managed Services": (410200, "CC200"), "Software": (410300, "CC300")}

# ---- FTE (actual vs plan): hiring delays in delivery
fte_plan = {"CC100": (62, 70), "CC200": (34, 36), "CC300": (24, 28), "CC400": (6, 6), "CC500": (10, 11), "CC600": (7, 7), "CC700": (4, 4), "CC800": (5, 5)}
fte_rows = []
for cc, (start, end) in fte_plan.items():
    plan = np.linspace(start, end, 12)
    for i, m in enumerate(MONTHS):
        lag = 0.0 if cc in ("CC400", "CC600", "CC700", "CC800") else min(i, 7) * 0.55
        act = max(start - 1, plan[i] - lag + rng.normal(0, 0.3)) if cc in ("CC100", "CC200", "CC300", "CC500") else plan[i]
        fte_rows.append((m, cc, round(act, 1), round(plan[i], 1)))
fte = pd.DataFrame(fte_rows, columns=["month", "cost_centre", "fte_actual", "fte_budget"])

# ---- costs per FTE and other drivers (monthly EUR)
sal = {"Delivery": 3650, "Commercial": 3900, "G&A": 3300}
func = CC.set_index("cost_centre")["function"].to_dict()
def personnel(fte_val, cc, i, actual):
    base = fte_val * sal[func[cc]] * (1.0 + (0.02 if actual and i >= 6 else 0.0))   # 2% pay rise from July (CCNL), not budgeted
    return {"sal": base, "soc": base * 0.30, "tfr": base * 0.0691, "rateo": base * 0.167}
other_budget = {  # account: (cost centre, monthly EUR)
    510400: ("CC400", 95000), 510500: ("CC300", 38000), 620100: ("CC600", 72000), 620200: ("CC600", 11000), 620300: ("CC500", 19000),
    620400: ("CC500", 26000), 620500: ("CC600", 15000), 620600: ("CC700", 9000), 620700: ("CC800", 31000), 620800: ("CC600", 6000), 620900: ("CC600", 7000),
    710100: ("CC600", 42000), 710200: ("CC300", 38000)}
gl, bud = [], []
for i, m in enumerate(MONTHS):
    b = bill[bill.month == m]
    for bu, (acc, cc) in rev_acc.items():
        gl.append((m, acc, cc, round(b[b.business_unit == bu].actual_eur.sum(), 2)))
        bud.append((m, acc, cc, round(b[b.business_unit == bu].budget_eur.sum(), 2)))
    gl.append((m, 410400, "CC600", round(rng.uniform(3000, 9000), 2))); bud.append((m, 410400, "CC600", 5000.0))
    for cc in CC.cost_centre:
        fa = fte[(fte.month == m) & (fte.cost_centre == cc)].iloc[0]
        pa, pb = personnel(fa.fte_actual, cc, i, True), personnel(fa.fte_budget, cc, i, False)
        accs = (510100, 510200) if func[cc] == "Delivery" else (610100, 610200)
        gl += [(m, accs[0], cc, round(pa["sal"], 2)), (m, accs[1], cc, round(pa["soc"], 2)), (m, 610300, cc, round(pa["tfr"], 2)), (m, 610400, cc, round(pa["rateo"], 2))]
        bud += [(m, accs[0], cc, round(pb["sal"], 2)), (m, accs[1], cc, round(pb["soc"], 2)), (m, 610300, cc, round(pb["tfr"], 2)), (m, 610400, cc, round(pb["rateo"], 2))]
    # subcontractors: budgeted low; actual high because hires were late (contractors fill the gap)
    sub_b = 70000 * season[i] / season.mean()
    sub_a = sub_b * (1.0 + 0.10 + 0.09 * min(i, 8)) * rng.normal(1, 0.04)
    gl.append((m, 510300, "CC100", round(sub_a, 2))); bud.append((m, 510300, "CC100", round(sub_b, 2)))
    for acc, (cc, mb) in other_budget.items():
        a = mb * rng.normal(1.0, 0.04)
        if acc == 510400: a = mb * (1.0 + 0.015 * i) * rng.normal(1, 0.02)          # cloud usage grows
        if acc == 620400 and m in ("2025-05", "2025-10"): a = mb * 2.6                # two trade fairs, budget spread evenly
        if acc == 620300: a = mb * (0.85 if i >= 6 else 1.0) * rng.normal(1, 0.05)    # travel cut in H2
        gl.append((m, acc, cc, round(a, 2))); bud.append((m, acc, cc, float(mb)))
    if i >= 5:
        gl.append((m, NEW_ACC[0], "CC700", round(rng.uniform(6000, 14000), 2)))      # new account, unmapped
gl = pd.DataFrame(gl, columns=["month", "account", "cost_centre", "amount_eur"])
bud = pd.DataFrame(bud, columns=["month", "account", "cost_centre", "amount_eur"])
names = dict(zip(ACC.account, ACC.account_name_it)); names[NEW_ACC[0]] = NEW_ACC[1]

# ---- write the 12 ERP trial-balance exports (Italian format, credit balances negative, 2 title lines)
def it_num(x): return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
ctrl = []
for i, m in enumerate(MONTHS):
    g = gl[gl.month == m].copy()
    g["saldo"] = np.where(g.account < 500000, -g.amount_eur, g.amount_eur)      # revenue = credit = negative
    g["dare"] = np.where(g.saldo > 0, g.saldo, 0.0); g["avere"] = np.where(g.saldo < 0, -g.saldo, 0.0)
    cc_out = g.cost_centre.copy()
    if m in ("2025-04", "2025-09"):                                               # messy cost-centre codes in two months
        cc_out = cc_out.str.replace("CC5", "cc5 ", regex=False).str.replace("CC8", "CC 8", regex=False)
    lines = [f"Alpivia Digital Services S.r.l. - Estrazione saldi contabili", f"Periodo: {IT_MON[i]} 2025 - Utente: contabilita"]
    cols = ["Periodo", "Conto", "Descrizione conto", "Centro di costo", "Dare", "Avere", "Saldo"]
    if m == "2025-10": cols = ["Conto", "Descrizione conto", "Periodo", "Centro di costo", "Dare", "Avere", "Saldo"]   # column order changed after an ERP update
    lines.append(";".join(cols))
    for r, c in zip(g.itertuples(), cc_out):
        rec = {"Periodo": f"{IT_MON[i]}-2025", "Conto": str(r.account), "Descrizione conto": names[r.account], "Centro di costo": c,
               "Dare": it_num(r.dare), "Avere": it_num(r.avere), "Saldo": it_num(r.saldo)}
        lines.append(";".join(rec[k] for k in cols))
    txt = "\r\n".join(lines) + "\r\n"
    (GL / f"GL_export_{m}.csv").write_bytes(txt.encode("cp1252"))
    if m == "2025-03":
        (GL / f"GL_export_{m} (1).csv").write_bytes(txt.encode("cp1252"))        # duplicate re-export left in the folder
    ctrl.append((m, len(g), round(g.dare.sum(), 2), round(g.avere.sum(), 2)))
pd.DataFrame(ctrl, columns=["month", "row_count", "total_dare", "total_avere"]).to_csv(SRC / "ERP_control_totals_2025.csv", index=False, sep=";", decimal=",")

# ---- budget workbook: wide, Italian month names, by account x cost centre
bw = bud.pivot_table(index=["account", "cost_centre"], columns="month", values="amount_eur", aggfunc="sum").reset_index()
bw.columns = ["Conto", "Centro di costo"] + IT_MON
bw.insert(1, "Descrizione conto", bw.Conto.map(names))
with pd.ExcelWriter(SRC / "Budget_2025.xlsx", engine="openpyxl") as xw:
    bw.to_excel(xw, sheet_name="Budget", index=False, startrow=2)
    ws = xw.sheets["Budget"]; ws["A1"] = "Budget 2025 approvato dal CdA (EUR) - valori positivi per ricavi e costi"; ws["A2"] = "Tassi di cambio di budget: USD 1,08 GBP 0,85 CHF 0,95 per EUR"
fte.to_csv(SRC / "HR_FTE_2025.csv", index=False, sep=";", decimal=",")
bill[["month", "business_unit", "client", "contract_currency", "budget_amount_ccy", "actual_amount_ccy"]].to_csv(SRC / "Billing_by_currency_2025.csv", index=False, sep=";", decimal=",")
CC.to_csv(REF / "cost_centres.csv", index=False); ACC.to_csv(REF / "accounts_mapping.csv", index=False)
json.dump({"budget_fx": BUD_FX, "seed": SEED, "new_unmapped_account": NEW_ACC[0]}, open(REF / "generation_notes.json", "w"), indent=1)
print("GL rows", len(gl), "| budget rows", len(bud), "| files", len(list(GL.glob("*.csv"))))
