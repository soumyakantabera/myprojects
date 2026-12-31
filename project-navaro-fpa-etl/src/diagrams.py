"""Draws the two process maps in reports/docs/requirements.md, from order to payment.

Run it with:  python src/diagrams.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Polygon, Circle
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "reports" / "docs"
_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next((f for f in ("IBM Plex Sans Condensed", "Arial") if f in _have), "DejaVu Sans")
INK, LANE, ACC, GW, EV = "#1b2a41", "#f3f6fa", "#1f5f8b", "#fff4d6", "#e3f1e6"


def swimlane(path, title, lanes, steps, edges, cols, colw=1.3, laneh=1.0, notes=()):
    W = 1.5 + cols * colw
    H = len(lanes) * laneh + 0.6
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.05, H - 0.25, title, fontsize=12.5, fontweight="bold", color=INK, va="center")
    pos = {}
    for i, ln in enumerate(lanes):
        y0 = H - 0.6 - (i + 1) * laneh
        ax.add_patch(
            plt.Rectangle((0, y0), W, laneh, fc=LANE if i % 2 == 0 else "white", ec="#c9d3df", lw=0.6)
        )
        ax.add_patch(plt.Rectangle((0, y0), 1.35, laneh, fc="#dde6f0", ec="#c9d3df", lw=0.6))
        ax.text(
            0.67,
            y0 + laneh / 2,
            ln,
            ha="center",
            va="center",
            fontsize=9.2,
            fontweight="bold",
            color=INK,
            wrap=True,
        )
    for sid, lane, col, text, kind in steps:
        x = 1.5 + col * colw + colw / 2
        y = H - 0.6 - (lane + 0.5) * laneh
        pos[sid] = (x, y, kind)
        if kind == "task":
            ax.add_patch(
                FancyBboxPatch(
                    (x - 0.58, y - 0.36),
                    1.16,
                    0.72,
                    boxstyle="round,pad=0.02,rounding_size=0.08",
                    fc="white",
                    ec=ACC,
                    lw=1.1,
                )
            )
        elif kind == "gw":
            ax.add_patch(
                Polygon(
                    [(x, y + 0.42), (x + 0.56, y), (x, y - 0.42), (x - 0.56, y)],
                    closed=True,
                    fc=GW,
                    ec="#b38600",
                    lw=1.1,
                )
            )
        else:
            ax.add_patch(Circle((x, y), 0.36, fc=EV, ec="#2e7d32", lw=1.4 if kind == "start" else 2.6))
        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            fontsize=8 if kind in ("start", "end") else (8.6 if kind == "gw" else 9.2),
            color=INK,
            wrap=True,
        )
    for a, b, *lab in edges:
        xa, ya, ka = pos[a]
        xb, yb, kb = pos[b]
        ra = 0.36 if ka in ("start", "end") else (0.56 if ka == "gw" else 0.58)
        rb = 0.36 if kb in ("start", "end") else (0.56 if kb == "gw" else 0.58)
        if abs(ya - yb) < 1e-6:
            s, e = (xa + ra * (1 if xb > xa else -1), ya), (xb - rb * (1 if xb > xa else -1), yb)
        else:
            ry_a = 0.36 if ka in ("start", "end") else (0.42 if ka == "gw" else 0.36)
            ry_b = 0.36 if kb in ("start", "end") else (0.42 if kb == "gw" else 0.36)
            s, e = (xa, ya + (-ry_a if yb < ya else ry_a)), (xb, yb + (ry_b if yb < ya else -ry_b))
            if ka != "gw" and abs(xa - xb) > 1e-6:
                s = (xa + (ra + 0.02) * (1 if xb > xa else -1), ya)  # leave from the side of the box
        ax.annotate(
            "",
            xy=e,
            xytext=s,
            arrowprops=dict(
                arrowstyle="-|>",
                color="#555",
                lw=0.9,
                connectionstyle=(
                    "arc3,rad=0.0"
                    if abs(xa - xb) < 1e-6 or abs(ya - yb) < 1e-6
                    else "angle,angleA=0,angleB=90,rad=4"
                ),
            ),
        )
        if lab and abs(ya - yb) < 1e-6:
            ax.text(
                s[0] - 0.2, s[1] + 0.2, lab[0], fontsize=8.4, color="#b35c00", ha="left", fontweight="bold"
            )
        elif lab:
            ax.text(
                s[0] + 0.12 * (1 if e[0] >= s[0] else -1) + (0.18 if abs(s[0] - e[0]) < 1e-6 else 0),
                s[1] + (0.12 if abs(s[1] - e[1]) < 1e-6 else (0.12 if e[1] > s[1] else -0.18)),
                lab[0],
                fontsize=8.4,
                color="#b35c00",
                ha="left",
                fontweight="bold",
            )
    for col, lane, txt in notes:
        x = 1.5 + col * colw + colw / 2
        y = H - 0.6 - (lane + 0.5) * laneh - 0.46
        ax.text(x, y, txt, fontsize=7.6, color="#b35c00", ha="center", va="top", style="italic")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


LANES = [
    "Customer\n(GDO, wholesaler)",
    "Sales and\ncustomer service",
    "Warehouse\n(Milan DC)",
    "Billing and\naccounting",
    "Credit and\ncontrolling",
]
# today: manual steps, late checks, Excel work at month end
swimlane(
    str(DOCS / "o2c_as_is.png"),
    "From order to payment, today (problems in orange) - Navaro Casa (made-up company)",
    LANES,
    [
        ("s", 0, 0, "Order by\nemail", "start"),
        ("o", 1, 1, "Retype order\ninto ERP", "task"),
        ("p", 2, 2, "Pick, pack,\nship (DDT)", "task"),
        ("i", 3, 3, "Invoice from\nDDT, send\nto SDI", "task"),
        ("c", 0, 4, "Pays late\n(Ri.Ba. or\ntransfer)", "task"),
        ("m", 3, 5, "Match bank\nlines by\nhand", "task"),
        ("x", 4, 6, "Export 3\nfiles, fix\nin Excel", "task"),
        ("r", 4, 7, "Monthly\nAR + KPI\npack", "task"),
        ("e", 4, 8, "Late\nreport", "end"),
    ],
    [("s", "o"), ("o", "p"), ("p", "i"), ("i", "c"), ("c", "m"), ("m", "x"), ("x", "r"), ("r", "e")],
    cols=9,
    notes=[
        (1, 1, "no credit check\nbefore shipping"),
        (3, 3, "SDI rejections\nseen days later"),
        (6, 4, "duplicates, date and\ncomma errors"),
        (7, 4, "about 3 hours\nevery month"),
    ],
)
# after the change: credit check with the order, automatic load, checks before the report
swimlane(
    str(DOCS / "o2c_to_be.png"),
    "From order to payment, proposed - Navaro Casa (made-up company)",
    LANES,
    [
        ("s", 0, 0, "Order\nin", "start"),
        ("o", 1, 1, "Enter order,\ncredit\ncheck", "task"),
        ("g1", 4, 2, "Within\nlimit?", "gw"),
        ("h", 4, 3, "Hold and\nreview", "task"),
        ("p", 2, 3, "Pick, pack,\nship (DDT)", "task"),
        ("i", 3, 4, "FatturaPA\nXML to SDI", "task"),
        ("g2", 3, 5, "SDI\naccepted?", "gw"),
        ("c", 0, 6, "Pays: bank\ntransfer or\nRi.Ba.", "task"),
        ("etl", 4, 7, "ETL: clean,\nreconcile,\nload", "task"),
        ("e", 4, 8, "KPIs and\nFP&A pack", "end"),
    ],
    [
        ("s", "o"),
        ("o", "g1"),
        ("g1", "p", "yes"),
        ("g1", "h", "no"),
        ("p", "i"),
        ("i", "g2"),
        ("g2", "c", "yes"),
        ("c", "etl"),
        ("etl", "e"),
    ],
    cols=9,
    notes=[
        (5, 3, "no: fix, resend within\n5 days of SDI rejection"),
        (7, 4, "runs in seconds;\nDQ log + quarantine"),
    ],
)
print("ok")
