"""Cleans the sales, the web orders and the weather. A row that cannot be used is kept in a separate table, with the reason."""

import numpy as np
import pandas as pd
from zoneinfo import ZoneInfo
from . import config as C

NUM = ["Lordo", "Sconti", "Resi", "Netto", "Costo"]


def it_number(s):
    return pd.to_numeric(
        s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce"
    )


def clean_pos(raw, stores):
    d = raw.copy()
    stats = {"pos_rows_in": len(d)}
    q = []
    d["date"] = pd.to_datetime(d["Data"], format="%d/%m/%Y", errors="coerce").dt.date
    code = d["Negozio"].str.strip().str.upper()
    by_name = {
        **{n.upper(): s for s, n in zip(stores.store_id, stores.store_name)},
        **{c.upper(): s for s, c in zip(stores.store_id, stores.city) if (stores.city == c).sum() == 1},
    }
    d["store_id"] = np.where(code.isin(stores.store_id), code, code.map(by_name))
    d["net_raw"] = d["Netto"]  # the text as it was, for the list of rejected rows
    for c in NUM:
        d[c] = it_number(d[c])
    d["transactions"] = pd.to_numeric(d["Scontrini"], errors="coerce")
    d["units"] = pd.to_numeric(d["Pezzi"], errors="coerce")
    bad = (
        d["date"].isna()
        | d["store_id"].isna()
        | d[NUM].isna().any(axis=1)
        | d[["transactions", "units"]].isna().any(axis=1)
    )
    q.append(d[bad].assign(reason="unreadable value (date, store or amount)"))
    d = d[~bad]
    gap = (d.Lordo - d.Sconti - d.Resi - d.Netto).abs() > C.NET_TOLERANCE_EUR
    q.append(d[gap].assign(reason="net does not equal gross - discounts - returns"))
    d = d[~gap]
    key = ["date", "store_id", "Categoria", "transactions", "units"] + NUM
    dup = d.duplicated(subset=key, keep="first")
    stats["pos_duplicates_removed"] = int(dup.sum())
    d = d[~dup]
    stats["pos_store_codes_fixed"] = int((code.loc[d.index] != d.store_id).sum())
    out = d.rename(
        columns={
            "Categoria": "category",
            "Lordo": "gross",
            "Sconti": "discounts",
            "Resi": "returns",
            "Netto": "net_sales",
            "Costo": "cost",
        }
    )
    out["channel"] = "Store"
    quarantine = (
        pd.concat(q)[["source_file", "Data", "Negozio", "Categoria", "net_raw", "reason"]]
        if q
        else pd.DataFrame()
    )
    stats["pos_rows_quarantined"] = len(quarantine)
    stats["pos_rows_out"] = len(out)
    return (
        out[
            [
                "date",
                "store_id",
                "channel",
                "category",
                "transactions",
                "units",
                "gross",
                "discounts",
                "returns",
                "net_sales",
                "cost",
                "source_file",
            ]
        ],
        quarantine.rename(columns={"Data": "date_raw", "Negozio": "store_raw", "Categoria": "category"}),
        stats,
    )


def clean_eshop(orders):
    rome = ZoneInfo("Europe/Rome")
    stats = {"eshop_events_in": len(orders)}
    o = pd.DataFrame(
        [
            {
                "order_id": x["order_id"],
                "created_at": x["created_at"],
                "updated_at": x["updated_at"],
                "status": x["status"],
                "email": x["customer"]["email"],
                "country": x["customer"]["country"],
                "shipping_fee": x["shipping_fee"],
                "lines": x["lines"],
                "refunds": x["refunds"],
                "source_file": x["_source_file"],
            }
            for x in orders
        ]
    )
    # the web shop can send an order twice: keep the last version
    o = o.sort_values(["order_id", "updated_at"]).drop_duplicates("order_id", keep="last")
    stats["eshop_duplicate_events_removed"] = stats["eshop_events_in"] - len(o)
    test = o.email.str.endswith(C.TEST_EMAIL_DOMAIN) | o.order_id.str.contains("TEST")
    stats["eshop_test_orders_removed"] = int(test.sum())
    o = o[~test]
    stats["eshop_not_revenue_removed"] = int((~o.status.isin(C.REVENUE_STATUSES)).sum())
    o = o[o.status.isin(C.REVENUE_STATUSES)]
    ts = pd.to_datetime(o.created_at, utc=True).dt.tz_convert(rome)
    o["date"] = ts.dt.date
    stats["eshop_orders_shifted_by_timezone"] = int(
        (ts.dt.date != pd.to_datetime(o.created_at, utc=True).dt.date).sum()
    )
    lines = o[["order_id", "date", "lines"]].explode("lines")
    ln = pd.json_normalize(lines["lines"])
    ln["order_id"] = lines.order_id.values
    ln["date"] = lines.date.values
    ln["gross"] = ln.qty * ln.unit_price
    ln["net_sales"] = ln.gross - ln.discount
    ln["cost"] = ln.qty * ln.unit_cost
    # refunds count on the day they are made, and are shared between the categories of the order by net sales
    ref = o[o.refunds.str.len() > 0][["order_id", "refunds"]].explode("refunds")
    ref = pd.DataFrame(
        {
            "order_id": ref.order_id.values,
            "amount": [r["amount"] for r in ref.refunds],
            "refund_date": [pd.Timestamp(r["created_at"]).tz_convert(rome).date() for r in ref.refunds],
        }
    )
    end = pd.Timestamp(f"{C.YEARS[-1]}-12-31").date()
    stats["eshop_refunds_after_period_excluded"] = int((ref.refund_date > end).sum())
    ref = ref[ref.refund_date <= end]  # a January refund belongs to next year's books
    share = ln.groupby(["order_id", "category"]).net_sales.sum() / ln.groupby("order_id").net_sales.sum()
    share = share.rename("share").reset_index().merge(ref, on="order_id")
    share["returns"] = share.amount * share.share
    cost_ratio = (
        (
            ln.groupby(["order_id", "category"]).cost.sum()
            / ln.groupby(["order_id", "category"]).net_sales.sum()
        )
        .rename("cost_ratio")
        .reset_index()
    )
    share = share.merge(cost_ratio, on=["order_id", "category"], how="left")
    share["cost_back"] = share.returns * share.cost_ratio  # returned goods go back to stock
    sales = (
        ln.groupby(["date", "category"])
        .agg(
            transactions=("order_id", "nunique"),
            units=("qty", "sum"),
            gross=("gross", "sum"),
            discounts=("discount", "sum"),
            net_sales=("net_sales", "sum"),
            cost=("cost", "sum"),
        )
        .reset_index()
    )
    rets = (
        share.groupby(["refund_date", "category"])[["returns", "cost_back"]]
        .sum()
        .reset_index()
        .rename(columns={"refund_date": "date"})
    )
    f = sales.merge(rets, on=["date", "category"], how="outer").fillna(
        {
            "transactions": 0,
            "units": 0,
            "gross": 0,
            "discounts": 0,
            "net_sales": 0,
            "cost": 0,
            "returns": 0,
            "cost_back": 0,
        }
    )
    f["net_sales"] = f.net_sales - f.returns  # refunds reduce net sales on the refund date
    f["cost"] = f.cost - f.cost_back
    f["store_id"], f["channel"], f["source_file"] = "ECOM", "Online", "orders_api"
    orders_out = o[["order_id", "date", "status", "country", "shipping_fee", "source_file"]].copy()
    orders_out["net_sales"] = o.order_id.map(ln.groupby("order_id").net_sales.sum())
    orders_out["n_lines"] = o.lines.str.len()
    stats["eshop_orders_out"] = len(orders_out)
    return (
        f[
            [
                "date",
                "store_id",
                "channel",
                "category",
                "transactions",
                "units",
                "gross",
                "discounts",
                "returns",
                "net_sales",
                "cost",
                "source_file",
            ]
        ],
        orders_out,
        stats,
    )


def build_dim_date(holidays, weather):
    d = pd.DataFrame({"date": pd.date_range(f"{C.YEARS[0]}-01-01", f"{C.YEARS[-1]}-12-31").date})
    d["year"] = [x.year for x in d.date]
    d["month"] = [x.month for x in d.date]
    d["month_key"] = [f"{x.year}-{x.month:02d}" for x in d.date]
    d["weekday"] = [x.weekday() for x in d.date]
    d["weekday_name"] = [x.strftime("%a") for x in d.date]
    d["is_weekend"] = (d["weekday"] >= 5).astype(int)
    hol = dict(zip(pd.to_datetime(holidays.date).dt.date, holidays.holiday))
    d["holiday"] = d.date.map(hol)
    d["is_holiday"] = d.holiday.notna().astype(int)
    return d


def build_weather(weather):
    w = weather.copy()
    w["date"] = pd.to_datetime(w.date).dt.date
    w["rain_day"] = (w.precip_mm.fillna(0) >= C.RAIN_MM).astype(int)
    return w
