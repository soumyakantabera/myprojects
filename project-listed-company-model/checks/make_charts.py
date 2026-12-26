"""Draws the six charts used in the one-pager, the brochure and the presentation.

Save the workbook in Excel first, then:   python checks/make_charts.py
The pictures are saved in the charts folder. It needs matplotlib:  pip install matplotlib
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
BOOK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "excel" / "Interpump_Model.xlsx"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "charts"
GREY, BLUE, RED, GREEN, DARK = "#BFC5D2", "#85B4E3", "#F28B71", "#7FCBAC", "#33384D"
INSTALLED = {f.name for f in font_manager.fontManager.ttflist}
FONT = next(f for f in ("Calibri", "Carlito", "Arial", "DejaVu Sans") if f in INSTALLED)
plt.rcParams.update({"font.family": FONT, "font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})

if not BOOK.exists(): sys.exit(f"File not found: {BOOK}")
wb = load_workbook(BOOK, data_only=True)
def row(sheet, cells): return [c.value for c in wb[sheet][cells][0]]
def col(sheet, cells): return [r[0].value for r in wb[sheet][cells]]
def ok(values): return all(isinstance(v, (int, float)) for v in values)
def save(fig, name):
    OUT.mkdir(exist_ok=True); fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=200); plt.close(fig); print("saved", f"{OUT.name}/{name}.png")
def skip(name): print("skipped", name, "(no data in the workbook yet)")
def columns(name, labels, values, tops, colour, size):
    fig, ax = plt.subplots(figsize=size); b = ax.bar([str(x) for x in labels], values, 0.6, color=colour)
    ax.bar_label(b, labels=tops, padding=4); ax.set_yticks([]); ax.tick_params(length=0); ax.axhline(0, color="#8A94A6", lw=0.8); ax.margins(y=0.18); save(fig, name)

years = row("Financials", "G5:I5"); revenue = row("Financials", "G6:I6")
if not ok(revenue) or not revenue[2]:
    sys.exit("The workbook has no saved results. Open it in Excel, save it and run this again.")

margin = row("Ratios_Peers", "G6:I6")
columns("1_revenue_and_margin", years, revenue, [f"{r:,.0f}\nEBITDA margin {m:.1%}" for r, m in zip(revenue, margin)], BLUE, (12, 4.5))

debt, times = row("Reclassified", "G13:I13"), row("Ratios_Peers", "G13:I13")
columns("2_net_debt", years, debt, [f"{d:,.0f}\n{t:.1f}x EBITDA" for d, t in zip(debt, times)], GREEN, (8, 4.9))

peers = [(n, v) for n, v in zip([*col("Ratios_Peers", "D37:D41"), "Interpump"], col("Ratios_Peers", "J37:J42")) if isinstance(v, (int, float))]
if len(peers) > 1:
    company = "Interpump"; peers.sort(key=lambda p: -p[1])
    fig, ax = plt.subplots(figsize=(9, 5.5)); b = ax.barh([p[0] for p in peers], [p[1] for p in peers], color=[BLUE if p[0] == company else GREY for p in peers])
    ax.bar_label(b, labels=[f"{p[1]:.1%}" for p in peers], padding=4); ax.invert_yaxis(); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.tick_params(length=0); ax.margins(x=0.12)
    save(fig, "3_margin_against_peers")
else: skip("3_margin_against_peers")

growth = {s: row("Forecast", f"G{r}:K{r}") for s, r in (("Upside", 8), ("Base", 7), ("Downside", 9))}
rate = {s: row("Forecast", f"G{r}:K{r}") for s, r in (("Upside", 13), ("Base", 12), ("Downside", 14))}
start = wb["Financials"]["I9"].value
if ok([start] + sum(growth.values(), []) + sum(rate.values(), [])):
    fig, ax = plt.subplots(figsize=(9, 5.5)); x = [years[2] + i for i in range(6)]
    lines = {}
    for s in growth:
        r, lines[s] = revenue[2], [start]
        for g, m in zip(growth[s], rate[s]): r *= 1 + g; lines[s].append(r * m)
    for s, colour in (("Upside", GREEN), ("Base", BLUE), ("Downside", RED)):
        ax.plot(x, lines[s], color=colour, lw=3, marker="o"); ax.annotate(f"{s} {lines[s][-1]:,.0f}", (x[-1], lines[s][-1]), xytext=(10, 0), textcoords="offset points", va="center")
    ax.annotate(f"{start:,.0f}", (x[0], start), xytext=(0, 12), textcoords="offset points", ha="center")
    ax.set_xticks(x); ax.set_yticks([]); ax.tick_params(length=0); ax.set_xlim(x[0] - 0.3, x[-1] + 1.4); ax.margins(y=0.2); save(fig, "4_forecast")
else: skip("4_forecast")

V = wb["Valuation"]; rf, erp, beta, ke, kd, wacc = (V[c].value for c in ("C14", "C15", "C18", "C20", "C23", "C26"))
if ok([rf, erp, beta, ke, kd, wacc]):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(0, rf * 100, 0.6, color=GREY); ax.bar(0, beta * erp * 100, 0.6, bottom=rf * 100, color=BLUE)
    ax.text(0, rf * 50, f"Risk-free rate {rf:.1%}", ha="center", va="center"); ax.text(0, (rf + beta * erp / 2) * 100, f"Beta {beta:.2f} x\nrisk premium {erp:.2%}", ha="center", va="center")
    for x, v, colour in ((1, kd, RED), (2, wacc, GREEN)): ax.bar(x, v * 100, 0.6, color=colour)
    for x, v in ((0, ke), (1, kd), (2, wacc)): ax.text(x, v * 100 + 0.15, f"{v:.1%}", ha="center", va="bottom", fontsize=16, fontweight="bold", color=DARK)
    ax.set_xticks([0, 1, 2], ["Cost of equity", "Cost of debt\nafter tax", "Cost of capital\n(WACC)"]); ax.set_yticks([]); ax.tick_params(length=0); ax.axhline(0, color="#8A94A6", lw=0.8); ax.margins(y=0.12)
    save(fig, "5_cost_of_capital")
else: skip("5_cost_of_capital")

ranges = [(n.replace("+/-", "±"), a, b) for n, a, b in ((r[0].value, r[1].value, r[2].value) for r in wb["Valuation"]["B68:D72"]) if ok([a, b])]
price = wb["Valuation"]["C46"].value
if ranges and isinstance(price, (int, float)):
    fig, ax = plt.subplots(figsize=(12, 4.8))
    for i, (n, a, b) in enumerate(ranges):
        ax.barh(i, b - a, left=a, height=0.5, color=GREY if "52" in n else BLUE); ax.text(a, i, f"{a:.1f} ", ha="right", va="center"); ax.text(b, i, f" {b:.1f}", ha="left", va="center")
    ax.axvline(price, color=RED, lw=2, ls="--"); ax.text(price, -0.75, f"Price {price:.2f}", ha="center", color=DARK, fontweight="bold")
    ax.set_yticks(range(len(ranges)), [r[0] for r in ranges]); ax.set_ylim(len(ranges) - 0.5, -1); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.tick_params(length=0); lo, hi = min(r[1] for r in ranges), max(r[2] for r in ranges); lo, hi = min(lo, price), max(hi, price); ax.set_xlim(lo - 0.1 * (hi - lo), hi + 0.1 * (hi - lo)); save(fig, "6_valuation_range")
else: skip("6_valuation_range")
