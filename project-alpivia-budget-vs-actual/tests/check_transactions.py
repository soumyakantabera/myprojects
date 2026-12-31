"""Checks that data/GL_transactions_2025.csv adds up to the ledger balances, per month, account and cost centre."""

import re
import sys
from pathlib import Path
import pandas as pd

SRC = Path(__file__).resolve().parents[1] / "data"


def num(s):
    return float(s.replace(".", "").replace(",", "."))


frames = []
for f in sorted((SRC / "gl_exports").glob("GL_export_*.csv")):
    if not re.fullmatch(r"GL_export_\d{4}-\d{2}\.csv", f.name):
        continue  # skip the duplicate March file
    d = pd.read_csv(f, sep=";", skiprows=2, dtype=str, encoding="cp1252")
    d["month"] = f.stem[-7:]
    frames.append(d)
g = pd.concat(frames)
g["account"] = g["Conto"].astype(int)
g["cost_centre"] = g["Centro di costo"].str.upper().str.replace(" ", "")
g["ledger"] = [-num(s) if a < 500000 else num(s) for s, a in zip(g["Saldo"], g["account"])]
t = pd.read_csv(SRC / "GL_transactions_2025.csv", sep=";", decimal=",")
t["month"] = t["date"].str[:7]
key = ["month", "account", "cost_centre"]
m = g.groupby(key)["ledger"].sum().to_frame().join(t.groupby(key)["amount_eur"].sum(), how="outer").fillna(0)
worst = (m.ledger - m.amount_eur).abs().max()
ok = worst < 0.005 and t.document.is_unique
print(
    f"{len(t)} transactions, {len(m)} balances, largest difference EUR {worst:.2f}: {'PASS' if ok else 'FAIL'}"
)
sys.exit(0 if ok else 1)
