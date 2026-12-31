"""Tests of the project:  python src/test_functional.py

Some use small examples typed here, the others read the database made by run_all.py. The results go to data/logs/test_results.md.
"""

import sys
import os
import sqlite3
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from src import config as C, transform, extract, validate

con = sqlite3.connect(C.DB)


def q(s):
    return pd.read_sql(s, con)


results = []


def test(tid, name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"error: {e}"
    results.append((tid, name, ok, detail))
    print(("PASS" if ok else "FAIL"), tid, name, "-", detail)


stores = extract.read_stores()


def order(oid, created, status="paid", email="a@example.com", lines=None, refunds=None):
    return {
        "order_id": oid,
        "created_at": created,
        "updated_at": created,
        "status": status,
        "customer": {"email": email, "country": "IT"},
        "shipping_fee": 0.0,
        "lines": lines
        or [
            {
                "sku": "AP-1",
                "category": "Apparel",
                "qty": 1,
                "unit_price": 100.0,
                "discount": 0.0,
                "unit_cost": 50.0,
            }
        ],
        "refunds": refunds or [],
        "_source_file": "unit",
    }


rep = (ROOT / "data" / "logs" / "validation_report.md").read_text()
test(
    "FT01",
    "POS duplicate rows removed and counted",
    lambda: (
        lambda n: (
            n == 144,
            f"{n} duplicate rows removed (2 re-synced days x 6 stores x 6 categories x 2 months = 144)",
        )
    )(int(rep.split("pos duplicates removed: ")[1].split("\n")[0])),
)
test(
    "FT02",
    "Store code variants mapped to the master",
    lambda: (
        q(
            "SELECT COUNT(*) n FROM fact_sales_daily f LEFT JOIN dim_store s ON s.store_id=f.store_id WHERE f.channel='Store' AND s.store_id IS NULL"
        ).n[0]
        == 0,
        "'mi02 ' and 'Como' mapped; no unknown store",
    ),
)
test(
    "FT03",
    "Corrupt amount quarantined with a reason",
    lambda: (lambda d: (len(d) == 1 and d.net_raw[0] == "#ERR", f"{len(d)} row: {d.reason[0]}"))(
        q("SELECT * FROM dq_quarantine")
    ),
)


def ft04():
    raw = pd.DataFrame(
        [
            {
                "Data": "02/05/2025",
                "Negozio": "MI01",
                "Categoria": "Bikes",
                "Scontrini": "3",
                "Pezzi": "3",
                "Lordo": "2.717,10",
                "Sconti": "81,10",
                "Resi": "80,48",
                "Netto": "2.555,52",
                "Costo": "1.734,86",
                "source_file": "unit",
            }
        ]
    )
    out, qq, _ = transform.clean_pos(raw, stores)
    return (abs(out.net_sales.iloc[0] - 2555.52) < 1e-9 and len(qq) == 0, "2.555,52 read as 2555.52")


test("FT04", "Italian number format parsed", ft04)


def ft05():
    a = order("WEB-1", "2025-03-01T10:00:00Z", status="pending")
    b = dict(a)
    b = {**a, "status": "paid", "updated_at": "2025-03-01T12:00:00Z"}
    _, o, s = transform.clean_eshop([a, b])
    return (
        len(o) == 1 and o.status.iloc[0] == "paid" and s["eshop_duplicate_events_removed"] == 1,
        "2 webhook events -> 1 paid order (latest kept)",
    )


test("FT05", "Web replay events: latest event kept", ft05)
test(
    "FT06",
    "Test orders excluded",
    lambda: (
        lambda s: (
            s["eshop_test_orders_removed"] == 1,
            f"{s['eshop_test_orders_removed']} of 1 test order (qa@ciclovia.test) removed",
        )
    )(
        transform.clean_eshop(
            [
                order("WEB-2", "2025-03-01T10:00:00Z", email="qa@ciclovia.test"),
                order("WEB-3", "2025-03-01T10:00:00Z"),
            ]
        )[2]
    ),
)
test(
    "FT07",
    "Cancelled and pending orders are not revenue",
    lambda: (lambda r: (len(r[1]) == 1, f"{len(r[1])} of 3 kept (only the paid one should stay)"))(
        transform.clean_eshop(
            [
                order("W4", "2025-03-01T10:00:00Z", "cancelled"),
                order("W5", "2025-03-01T10:00:00Z", "pending"),
                order("W6", "2025-03-01T10:00:00Z"),
            ]
        )
    ),
)
test(
    "FT08",
    "UTC timestamp moved to the Rome date",
    lambda: (
        lambda o: (
            str(o.date.iloc[0]) == "2025-07-11",
            "2025-07-10T22:30Z -> 11 Jul 2025 in Rome (summer time)",
        )
    )(transform.clean_eshop([order("W7", "2025-07-10T22:30:00Z")])[1]),
)


def ft09():
    f, _, _ = transform.clean_eshop(
        [
            order(
                "W8",
                "2025-03-01T10:00:00Z",
                "refunded",
                refunds=[{"amount": 100.0, "created_at": "2025-03-10T09:00:00Z"}],
            )
        ]
    )
    day = f[f.date.astype(str) == "2025-03-10"].iloc[0]
    sale = f[f.date.astype(str) == "2025-03-01"].iloc[0]
    return (
        abs(day.net_sales + 100) < 1e-9 and abs(day.cost + 50) < 1e-9 and abs(sale.net_sales - 100) < 1e-9,
        "sale +100 on 1 Mar; refund -100 net and -50 cost on 10 Mar",
    )


test("FT09", "Refund booked on its date, goods back to stock", ft09)
test(
    "FT10",
    "Like-for-like excludes the Brescia refurbishment month",
    lambda: (
        lambda d: (
            d.is_lfl[0] == 0,
            f"BS01 Feb 2025: {d.days_cy[0]} vs {d.days_py[0]} trading days -> not like-for-like",
        )
    )(q("SELECT * FROM v_lfl_store_month WHERE store_id='BS01' AND month_key='2025-02'")),
)


def ft11():
    k = q("SELECT * FROM v_kpi_monthly WHERE month_key='2025-05'").set_index("channel")
    s = (
        q(
            "SELECT channel, SUM(net_sales) n FROM fact_sales_daily WHERE substr(date,1,7)='2025-05' GROUP BY channel"
        )
        .set_index("channel")
        .n
    )
    ok = (
        abs(
            k.loc["Total", "m4_sales_per_category_purchase"]
            - k.loc["Total", "m1_net_sales"] / k.loc["Total", "m3_category_purchases"]
        )
        < 0.01
        and abs(k.loc["Total", "m6_online_share_pct"] - 100 * s["Online"] / s.sum()) < 0.01
    )
    return (
        ok,
        f"May 2025: sales per category purchase {k.loc['Total', 'm4_sales_per_category_purchase']} = net sales / category purchases; online share {k.loc['Total', 'm6_online_share_pct']}%",
    )


test("FT11", "KPI arithmetic recomputed from the facts", ft11)
test(
    "FT12",
    "Exception view finds the planted outage",
    lambda: (
        lambda d: (
            ((d.item == "MB01") & (d.period == "2025-06-07")).any(),
            f"MB01 2025-06-07 flagged 'Unexplained: ask the store'; {len(d)} unexplained day(s) in total (1 with the cached weather)",
        )
    )(q("SELECT * FROM v_exceptions WHERE likely_cause LIKE 'Unexplained%'")),
)
test(
    "FT13",
    "Reconciliation and rules all pass",
    lambda: (
        "FAIL" not in rep.split("## Reconciliation")[1],
        rep.split("## Reconciliation and rules: ")[1].split("\n")[0],
    ),
)
test(
    "FT14",
    "Every store-day has weather, source recorded",
    lambda: (
        lambda d: (
            q("SELECT COUNT(*) n FROM v_sales WHERE rain_day IS NULL").n[0] == 0,
            "sources: " + ", ".join(f"{a} {b}" for a, b in zip(d.weather_source, d.n)),
        )
    )(q("SELECT weather_source, COUNT(DISTINCT city) n FROM fact_weather GROUP BY 1")),
)
test(
    "FT15",
    "Weekend flag matches the calendar",
    lambda: (
        lambda d: (
            (d.is_weekend == pd.to_datetime(d.date).dt.day_of_week.ge(5)).all()
            and d.is_weekend.sum() == 208
            and len(d) == 731,
            f"{d.is_weekend.sum()} weekend days out of {len(d)}",
        )
    )(q("SELECT date, is_weekend FROM dim_date")),
)


def ft16():
    d = q(
        "SELECT f.store_id, f.date, SUM(f.net_sales) net, w.rain_day FROM fact_sales_daily f JOIN dim_store s ON s.store_id=f.store_id JOIN fact_weather w ON w.city=s.city AND w.date=f.date JOIN dim_date c ON c.date=f.date WHERE c.is_holiday=0 GROUP BY f.store_id, f.date"
    )
    t = pd.to_datetime(d.date)
    d["y"], d["m"], d["wd"] = t.dt.year, t.dt.month, t.dt.day_of_week
    key = ["store_id", "y", "m", "wd"]
    dry = d[d.rain_day == 0].groupby(key).net.mean().rename("dry").reset_index()
    x = d[d.rain_day == 1].merge(dry, on=key)
    g = x.groupby("y")[["net", "dry"]].sum()
    eff = 100 * (g.net / g.dry - 1)
    k = q("SELECT year, rain_day_effect_pct e FROM v_kpi_annual WHERE channel='Store'").set_index("year").e
    return (
        (k - eff).abs().max() < 0.01,
        "same store, month and weekday: " + ", ".join(f"{y} {v:.1f}%" for y, v in k.items()),
    )


test("FT16", "Rain effect recomputed from the facts", ft16)


def ft17():
    s = pd.DataFrame(
        [(a, f"{y}-{m:02d}-15") for a in ("MI01", "ECOM") for y in C.YEARS for m in range(1, 13)],
        columns=["store_id", "date"],
    )
    gap = validate.missing_months(s[~((s.store_id == "MI01") & (s.date == "2025-06-15"))], ["MI01"])
    return (
        validate.missing_months(s, ["MI01"]) == [] and gap == [("MI01", "2025-06")],
        "June 2025 removed for MI01 -> reported as missing",
    )


test("FT17", "A missing month is caught", ft17)
test(
    "FT18",
    "Too many unusable rows stop the run",
    lambda: (
        validate.quarantine_ok(1000, 10) and not validate.quarantine_ok(1000, 11),
        "10 of 1000 rows accepted, 11 of 1000 refused",
    ),
)
ok = sum(r[2] for r in results)
lines = [
    "# Functional test results",
    "",
    f"Run {dt.datetime.now().isoformat(timespec='seconds')}: **{ok}/{len(results)} passed**",
    "",
    "| ID | Test | Result | Evidence |",
    "|---|---|---|---|",
]
lines += [f"| {a} | {b} | {'PASS' if c else 'FAIL'} | {d} |" for a, b, c, d in results]
(ROOT / "data" / "logs" / "test_results.md").write_text("\n".join(lines) + "\n")
print(f"{ok}/{len(results)} passed")
sys.exit(0 if ok == len(results) else 1)
