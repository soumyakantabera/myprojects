"""Draws the charts used in the one-pager, the brochure and the presentation, from the tables in exports/powerbi.

Run it after run_all.py:   python src/make_charts.py
The pictures are saved in the charts folder. It needs matplotlib:  pip install matplotlib
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "exports" / "powerbi", ROOT / "charts"
OUT.mkdir(exist_ok=True)
GREY, BLUE, RED, GREEN = "#BFC5D2", "#85B4E3", "#F28B71", "#7FCBAC"
INSTALLED = {f.name for f in font_manager.fontManager.ttflist}
FONT = next(f for f in ("Calibri", "Carlito", "Arial", "DejaVu Sans") if f in INSTALLED)
plt.rcParams.update({"font.family": FONT, "font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})

def read(name, **kw): return pd.read_csv(DATA / f"{name}.csv", **kw)
def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=200); plt.close(fig); print("saved", f"charts/{name}.png")
def columns(name, labels, series, fmt, size=(10, 4.5), red=None):
    """Column chart. series is a list of (legend, values, colour)."""
    fig, ax = plt.subplots(figsize=size); w = 0.8 / len(series)
    for i, (legend, values, colour) in enumerate(series):
        x = [k - 0.4 + w * (i + 0.5) for k in range(len(labels))]
        bars = ax.bar(x, values, w * 0.95, color=[RED if k == red else colour for k in range(len(labels))], label=legend)
        ax.bar_label(bars, labels=[fmt(v) for v in values], padding=3, fontsize=10 if len(labels) > 8 else 13)
    ax.set_xticks(range(len(labels)), labels); ax.set_yticks([]); ax.axhline(0, color="#8A94A6", lw=0.8); ax.tick_params(length=0)
    if min(min(s[1]) for s in series) < 0: ax.xaxis.tick_top(); ax.spines["bottom"].set_visible(False)
    if len(series) > 1: ax.legend(frameon=False, ncols=2, loc="lower center", bbox_to_anchor=(0.5, 1.08))
    save(fig, name)
def bars(name, labels, values, colour):
    fig, ax = plt.subplots(figsize=(9, 4.5)); b = ax.barh(labels, values, color=[RED if v < 0 else colour for v in values])
    ax.bar_label(b, labels=[f"{v:+.1f}%" for v in values], padding=4); ax.invert_yaxis(); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    ax.axvline(0, color="#8A94A6", lw=0.8); ax.tick_params(length=0); ax.margins(x=0.12); save(fig, name)

sales = read("fact_sales_daily", parse_dates=["date"]); year, month = sales.date.dt.year, sales.date.dt.month
m = sales.groupby([year, month]).net_sales.sum() / 1000
columns("1_sales_by_month", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), [(str(y), list(m[y]), c) for y, c in ((2024, GREY), (2025, BLUE))], lambda v: f"{v:,.0f}", (12, 4.5))

names = read("dim_store").set_index("store_id").store_name.str.replace("Ciclovia ", "")
l = read("v_lfl_store_month"); l = l[l.is_lfl == 1].groupby("store_id")[["net_cy", "net_py"]].sum()
g = ((l.net_cy / l.net_py - 1) * 100).sort_values(ascending=False); bars("2_growth_by_shop", list(names[g.index]), list(g), BLUE)

s = sales[year == 2025].groupby("channel")[["net_sales", "cost", "returns", "gross"]].sum()
margin, back = 100 * (1 - s.cost / s.net_sales), 100 * s.returns / s.gross
columns("3_shops_and_web_shop", ["Gross margin", "Goods returned"], [("Shops", [margin.Store, back.Store], GREY), ("Web shop", [margin.Online, back.Online], BLUE)], lambda v: f"{v:.1f}%", (8, 4.5))

c = sales.pivot_table(index="category", columns=year, values="net_sales", aggfunc="sum")
g = ((c[2025] / c[2024] - 1) * 100).sort_values(ascending=False); bars("4_growth_by_category", list(g.index), list(g), GREEN)

day = read("v_store_day", parse_dates=["date"]); rain = read("v_rain_effect")
avg = day.groupby([day.date.dt.year, "rain_day"]).net_sales.mean().unstack(); simple = 100 * (avg[1] / avg[0] - 1)
r = rain.groupby(rain.month_key.str[:4].astype(int))[["rain_net", "expected_net"]].sum(); fair = 100 * (r.rain_net / r.expected_net - 1)
columns("5_effect_of_rain", ["Simple average", "Compared fairly"], [(str(y), [simple[y], fair[y]], k) for y, k in ((2024, GREY), (2025, BLUE))], lambda v: f"{v:.0f}%", (8, 4.5))

z = day[(day.store_id == "MB01") & day.date.between("2025-04-12", "2025-06-14") & (day.date.dt.weekday == 5)]
v = list(z.net_sales / 1000); columns("6_monza_saturdays", [f"{d.day} {d:%b}" for d in z.date], [("Sales", v, BLUE)], lambda x: f"{x:.1f}", (10, 4.5), red=v.index(min(v)))
