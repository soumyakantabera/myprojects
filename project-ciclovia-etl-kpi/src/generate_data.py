"""Creates the source files of Ciclovia Sport S.r.l., a made-up bike retailer: 24 monthly till files, two files of web orders and the list of shops.
The rain is real (Milan, Open-Meteo, CC BY 4.0). How much a rainy day costs is made up: sales x 0.82, then adjusted with RAIN_LIFT.
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
rng = np.random.default_rng(2026)
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data"
REF = ROOT / "data"
STORES = pd.DataFrame(
    [
        ("MI01", "Milano Centro", "Milano", 45.4642, 9.1900, 620, "2015-03-01", 1.30, True),
        ("MI02", "Milano Navigli", "Milano", 45.4520, 9.1750, 480, "2018-09-15", 1.05, True),
        ("MB01", "Monza", "Monza", 45.5845, 9.2744, 540, "2016-04-01", 0.95, True),
        ("BG01", "Bergamo", "Bergamo", 45.6983, 9.6773, 510, "2017-05-20", 0.90, False),
        ("BS01", "Brescia", "Brescia", 45.5416, 10.2118, 560, "2019-03-01", 0.92, True),
        ("CO01", "Como", "Como", 45.8081, 9.0852, 430, "2020-06-01", 0.80, True),
    ],
    columns=["store_id", "store_name", "city", "lat", "lon", "sqm", "opened", "size_factor", "open_sunday"],
)
# daily base net EUR per store, gross margin, cost share check
CATS = {
    "Bikes": (2100, 0.30, 0.62),
    "E-bikes": (3400, 0.27, 0.66),
    "Components": (900, 0.42, 0.55),
    "Apparel": (1200, 0.50, 0.48),
    "Accessories": (700, 0.52, 0.45),
    "Workshop": (600, 0.70, 0.30),
}
SEAS = {
    "Bikes": [0.45, 0.55, 0.85, 1.25, 1.45, 1.40, 1.15, 0.80, 1.20, 0.95, 0.70, 1.10],
    "E-bikes": [0.45, 0.55, 0.85, 1.20, 1.40, 1.35, 1.10, 0.80, 1.25, 1.00, 0.75, 1.20],
    "Components": [0.70, 0.75, 0.95, 1.15, 1.25, 1.20, 1.10, 0.85, 1.10, 1.00, 0.85, 0.80],
    "Apparel": [1.05, 0.90, 0.95, 1.00, 1.05, 1.05, 0.95, 0.80, 1.00, 1.05, 1.10, 1.35],
    "Accessories": [0.80, 0.80, 0.95, 1.10, 1.15, 1.10, 1.05, 0.85, 1.05, 1.00, 0.95, 1.30],
    "Workshop": [0.55, 0.65, 1.10, 1.40, 1.40, 1.25, 1.05, 0.75, 1.15, 0.95, 0.70, 0.55],
}
GROWTH25 = {
    "Bikes": 0.95,
    "E-bikes": 1.12,
    "Components": 1.02,
    "Apparel": 1.03,
    "Accessories": 1.04,
    "Workshop": 1.06,
}
w = json.load(open(ROOT / "data" / "weather" / "open_meteo_Milano_2024_2025.json"))["daily"]
RAIN = {d: (p or 0) >= 1.0 for d, p in zip(w["time"], w["precipitation_sum"])}
TEMP = dict(zip(w["time"], w["temperature_2m_mean"]))


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    da = ((h + l - 7 * m + 114) % 31) + 1
    return datetime(y, mo, da).date()


def holidays(y):
    e = easter(y)
    return {
        datetime(y, 1, 1).date(): "Capodanno",
        datetime(y, 1, 6).date(): "Epifania",
        e: "Pasqua",
        e + timedelta(days=1): "Lunedi dell'Angelo",
        datetime(y, 4, 25).date(): "Festa della Liberazione",
        datetime(y, 5, 1).date(): "Festa del Lavoro",
        datetime(y, 6, 2).date(): "Festa della Repubblica",
        datetime(y, 8, 15).date(): "Ferragosto",
        datetime(y, 11, 1).date(): "Ognissanti",
        datetime(y, 12, 8).date(): "Immacolata",
        datetime(y, 12, 25).date(): "Natale",
        datetime(y, 12, 26).date(): "Santo Stefano",
    }


HOL = {**holidays(2024), **holidays(2025)}
CLOSED = {
    datetime(y, m, d).date() for y in (2024, 2025) for (m, d) in [(1, 1), (5, 1), (8, 15), (12, 25), (12, 26)]
} | {easter(2024), easter(2025)}
REFURB = (datetime(2025, 2, 3).date(), datetime(2025, 2, 23).date())  # Brescia closed for refurbishment
OUTAGE_DAY = next(
    d
    for d in w["time"]
    if d.startswith("2025-06")
    and datetime.fromisoformat(d).weekday() == 5
    and not RAIN[d]
    and d >= "2025-06-07"
)
pos_rows = []
days = pd.date_range("2024-01-01", "2025-12-31").date
for d in days:
    ds = d.isoformat()
    m = d.month - 1
    wd = d.weekday()
    y = d.year
    rain = RAIN[ds]
    t = TEMP[ds]
    for s in STORES.itertuples():
        if d in CLOSED:
            continue
        if wd == 6 and not s.open_sunday:
            continue
        if s.store_id == "BS01" and REFURB[0] <= d <= REFURB[1]:
            continue
        dayf = {0: 0.80, 1: 0.85, 2: 0.90, 3: 0.95, 4: 1.10, 5: 1.55, 6: 0.85}[wd] * (
            1.25 if (d.month == 12 and d.day == 7 and s.city == "Milano") else 1.0
        )
        dayf *= 0.82 if rain else 1.0
        dayf *= 1.0 + max(0.0, min(0.08, (t - 12) * 0.006)) if t is not None else 1.0
        storef = (
            s.size_factor
            * (0.92 if (s.store_id == "CO01" and y == 2025) else 1.0)
            * (1.06 if (s.store_id == "BS01" and y == 2025 and d > REFURB[1]) else 1.0)
        )
        if d in HOL and d not in CLOSED:
            dayf *= 0.6
        if s.store_id == "MB01" and ds == OUTAGE_DAY:
            dayf *= 0.35  # card terminals down most of a dry Saturday (added on purpose)
        for cat, (base, gm, _) in CATS.items():
            net = (
                0.6
                * base
                * SEAS[cat][m]
                * dayf
                * storef
                * (GROWTH25[cat] if y == 2025 else 1.0)
                * rng.lognormal(0, 0.18)
            )
            avg_ticket = {
                "Bikes": 780,
                "E-bikes": 2650,
                "Components": 48,
                "Apparel": 62,
                "Accessories": 29,
                "Workshop": 55,
            }[cat]
            trx = max(1, int(round(net / avg_ticket * rng.uniform(0.9, 1.1))))
            units = max(
                trx,
                int(
                    round(
                        trx
                        * {
                            "Bikes": 1.02,
                            "E-bikes": 1.0,
                            "Components": 1.7,
                            "Apparel": 1.9,
                            "Accessories": 2.2,
                            "Workshop": 1.0,
                        }[cat]
                    )
                ),
            )
            disc = net * rng.uniform(0.02, 0.07) * (1.8 if d.month in (1, 7) else 1.0)
            ret = net * rng.uniform(0.0, 0.035) if cat not in ("Workshop",) else 0.0
            gross = net + disc + ret
            cost = (net) * (1 - gm) * rng.normal(1, 0.02)
            pos_rows.append(
                (
                    d,
                    s.store_id,
                    cat,
                    trx,
                    units,
                    round(gross, 2),
                    round(disc, 2),
                    round(ret, 2),
                    round(net, 2),
                    round(cost, 2),
                )
            )
pos = pd.DataFrame(
    pos_rows,
    columns=[
        "date",
        "store_id",
        "category",
        "transactions",
        "units",
        "gross",
        "discounts",
        "returns",
        "net",
        "cost",
    ],
)
# each shop gets its own good and bad days, and a milder rain effect. Monthly totals per shop and category do not move.
RAIN_LIFT = 1.05
SHOP_NOISE = 0.07
SHOP_SEED = 2
rng2 = np.random.default_rng(SHOP_SEED)


def vary_days(p):
    p = p.copy()
    dts = pd.to_datetime(p.date)
    keys = sorted(set(zip(p.date, p.store_id)))
    f = {
        k: float(np.exp(rng2.normal(0, SHOP_NOISE))) * (RAIN_LIFT if RAIN[k[0].isoformat()] else 1.0)
        for k in keys
    }
    p["f"] = [f[k] for k in zip(p.date, p.store_id)]
    # the odd Monza Saturday and the ones it is compared with
    keep = (p.store_id == "MB01") & (dts >= "2025-04-12") & (dts <= "2025-06-14") & (dts.dt.weekday == 5)
    aug = p[(dts.dt.year == 2025) & (dts.dt.month == 8)].iloc[40]  # becomes the broken row below
    keep |= (p.date == aug.date) & (p.store_id == aug.store_id)
    for _, i in p[~keep].groupby([dts.dt.year, dts.dt.month, "store_id", "category"]).groups.items():
        w = p.loc[i, "f"]
        for c in ("discounts", "returns", "net", "cost"):
            old = p.loc[i, c]
            new = old * w
            if old.sum() == 0:
                continue
            new = (new * old.sum() / new.sum()).round(2)
            new[new.idxmax()] += round(old.sum() - new.sum(), 2)
            p.loc[i, c] = new.round(2)
    ch = ~keep
    p.loc[ch, "gross"] = (p.net + p.discounts + p.returns)[ch].round(2)
    return p.drop(columns="f")


pos = vary_days(pos)


def it(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


NAMES = dict(zip(STORES.store_id, STORES.store_name))
for (yy, mm), g in pos.groupby([pd.to_datetime(pos.date).dt.year, pd.to_datetime(pos.date).dt.month]):
    g = g.copy()
    if (yy, mm) in ((2025, 3), (2025, 11)):  # two days exported twice
        dup_days = sorted(g.date.unique())[9:11]
        g = pd.concat([g, g[g.date.isin(dup_days)]])
    lines = ["Data;Negozio;Categoria;Scontrini;Pezzi;Lordo;Sconti;Resi;Netto;Costo"]
    for k, r in enumerate(g.itertuples()):
        store = r.store_id
        if yy == 2025 and mm in (5, 6) and store == "MI02" and k % 3 == 0:
            store = "mi02 "  # codes written in different ways
        if yy == 2024 and mm == 10 and store == "CO01" and k % 4 == 0:
            store = "Como"  # name instead of code
        net = it(r.net)
        if yy == 2025 and mm == 8 and k == 40:
            net = "#ERR"  # broken row, as after a till crash
        lines.append(
            ";".join(
                [
                    r.date.strftime("%d/%m/%Y"),
                    store,
                    r.category,
                    str(r.transactions),
                    str(r.units),
                    it(r.gross),
                    it(r.discounts),
                    it(r.returns),
                    net,
                    it(r.cost),
                ]
            )
        )
    (SRC / "pos_exports" / f"POS_vendite_{yy}-{mm:02d}.csv").write_text(
        "\r\n".join(lines) + "\r\n", encoding="utf-8"
    )
# e-shop orders (API export, UTC timestamps, nested lines)
orders = []
oid = 100000
rng3 = np.random.default_rng(77)
customers = []
# 02:00 to 23:59, evening peak
HOURS = np.array(
    [0.4, 0.2, 0.2, 0.3, 0.8, 1.6, 2.8, 3.8, 4.6, 5, 5.2, 5.2, 5, 5, 5.2, 5.6, 6.2, 6.6, 7.2, 8, 8, 6.4]
)


def order_second(s):
    """Even second of the day -> realistic order time. Orders between 00:00 and 02:00 keep their time."""
    if s < 7200:
        return s
    return int(
        7200 + 3600 * np.interp((s - 7200) / 79200, np.r_[0, HOURS.cumsum() / HOURS.sum()], np.arange(23))
    )


SKU = {
    "Bikes": ("BK", 690),
    "E-bikes": ("EB", 2490),
    "Components": ("CP", 39),
    "Apparel": ("AP", 55),
    "Accessories": ("AC", 24),
}


def office_hours(u):
    """Refunds are booked on the same Rome date, between 09:00 and 18:00."""
    l = u.astimezone(ROME)
    return l.replace(hour=int(rng3.integers(9, 18))).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


for d in days:
    ds = d.isoformat()
    m = d.month - 1
    y = d.year
    wd = d.weekday()
    lam = (
        21
        * {0: 1.05, 1: 1.0, 2: 1.0, 3: 1.0, 4: 0.95, 5: 0.85, 6: 1.15}[wd]
        * (1.10 if RAIN[ds] else 1.0)
        * (1.15 if y == 2025 else 1.0)
        * [0.85, 0.8, 0.9, 1.05, 1.1, 1.05, 0.95, 0.85, 1.0, 1.0, 1.25, 1.45][m]
    )
    if d.month == 11 and 24 <= d.day <= 30:
        lam *= 1.9  # Black Friday week
    for _ in range(rng.poisson(lam)):
        oid += 1
        sec = int(rng.integers(0, 86399))
        even = (datetime(y, d.month, d.day, tzinfo=ROME) + timedelta(seconds=sec)).astimezone(timezone.utc)
        local = datetime(y, d.month, d.day, tzinfo=ROME) + timedelta(seconds=order_second(sec))
        local = local.replace(tzinfo=ROME)
        utc = local.astimezone(timezone.utc)
        n_lines = int(rng.choice([1, 1, 1, 2, 2, 3]))
        cats = rng.choice(list(SKU), size=n_lines, p=[0.035, 0.025, 0.36, 0.32, 0.26])
        lines = []
        for c in cats:
            pre, price = SKU[c]
            qty = 1 if c in ("Bikes", "E-bikes") else int(rng.integers(1, 3))
            up = round(price * rng.uniform(0.8, 1.3), 2)
            disc = round(
                up
                * qty
                * (rng.uniform(0.1, 0.25) if d.month == 11 and d.day >= 24 else rng.uniform(0, 0.08)),
                2,
            )
            gm = CATS[c][1] - 0.03
            lines.append(
                {
                    "sku": f"{pre}-{int(rng.integers(1000, 9999))}",
                    "category": c,
                    "qty": qty,
                    "unit_price": up,
                    "discount": disc,
                    "unit_cost": round(up * (1 - gm), 2),
                }
            )
        status = rng.choice(
            ["paid", "paid", "paid", "paid", "paid", "paid", "paid", "paid", "refunded", "cancelled"], p=None
        )
        o = {
            "order_id": f"WEB-{oid}",
            "created_at": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updated_at": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": str(status),
            "customer": {
                "email": f"cust{int(rng.integers(1, 9e5))}@example.com",
                "country": str(rng.choice(["IT", "IT", "IT", "IT", "CH", "DE", "FR"])),
            },
            "shipping_fee": 0.0 if sum(l["unit_price"] * l["qty"] for l in lines) > 99 else 6.9,
            "lines": lines,
            "refunds": [],
        }
        if status == "refunded":
            o["refunds"] = [
                {
                    "amount": round(sum(l["unit_price"] * l["qty"] - l["discount"] for l in lines), 2),
                    "created_at": office_hours(even + timedelta(days=int(rng.integers(3, 20)))),
                }
            ]
        if o["customer"]["country"] != "IT" and rng3.random() < 0.6:
            o["customer"]["country"] = "IT"  # a local retailer sells mostly in Italy
        if len(customers) > 200 and rng3.random() < 0.22:
            o["customer"] = dict(customers[int(rng3.integers(0, len(customers)))])  # returning customer
        customers.append(o["customer"])
        orders.append(o)
# problems added on purpose: test orders, orders sent twice, the second time with an update
for k in range(0, 40):
    t = dict(orders[k * (len(orders) // 45)])
    t = json.loads(json.dumps(t))
    t["order_id"] = f"WEB-TEST-{k}"
    t["customer"]["email"] = f"qa{k}@ciclovia.test"
    orders.append(t)
for k in range(1, 61):
    orders[k * (len(orders) // 70)]["status"] = "pending"
    orders[k * (len(orders) // 70)]["refunds"] = []  # the first time the payment is pending
    o = json.loads(json.dumps(orders[k * (len(orders) // 70)]))
    o["status"] = "paid"
    o["updated_at"] = (
        datetime.strptime(o["created_at"], "%Y-%m-%dT%H:%M:%SZ") + timedelta(hours=2)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    orders.append(o)
for y in (2024, 2025):
    batch = [o for o in orders if o["created_at"][:4] == str(y)]
    json.dump(
        {
            "source": "Ciclovia web shop API v2 (export)",
            "exported_at": f"{y+1}-01-02T06:00:00Z",
            "count": len(batch),
            "orders": batch,
        },
        open(SRC / "web_orders" / f"orders_{y}.json", "w"),
    )
STORES.drop(columns=["size_factor"]).to_csv(REF / "stores.csv", index=False)
pd.DataFrame([{"date": d.isoformat(), "holiday": n} for d, n in sorted(HOL.items())]).to_csv(
    REF / "holidays_IT_2024_2025.csv", index=False
)
print(
    "POS rows", len(pos), "| orders", len(orders), "| files", len(list((SRC / "pos_exports").glob("*.csv")))
)
