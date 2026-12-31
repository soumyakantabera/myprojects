"""Twelve checks on the loaded data. Each one gives its name, True or False, and a short note."""

import pandas as pd
from . import config as C


def missing_months(sales, stores):
    """Store-months (and web-shop months) with no sales at all: usually a file that was not saved in the folder."""
    have = {(s, str(d)[:7]) for s, d in zip(sales.store_id, sales.date)}
    return [
        (s, f"{y}-{m:02d}")
        for s in [*stores, "ECOM"]
        for y in C.YEARS
        for m in range(1, 13)
        if (s, f"{y}-{m:02d}") not in have
    ]


def quarantine_ok(rows_in, rows_out):
    return rows_out <= C.MAX_QUARANTINE_SHARE * rows_in


def run(con, pos_raw, pos_clean, pos_q, eshop_sales, orders, stats, weather):
    out = []

    def add(name, ok, detail):
        return out.append((name, bool(ok), detail))

    wh = pd.read_sql(
        "SELECT channel, SUM(net_sales) net, COUNT(*) n FROM fact_sales_daily GROUP BY channel", con
    ).set_index("channel")
    add(
        "Rows in = rows out + duplicates + quarantined (POS)",
        stats["pos_rows_in"]
        == stats["pos_rows_out"] + stats["pos_duplicates_removed"] + stats["pos_rows_quarantined"],
        f"{stats['pos_rows_in']} = {stats['pos_rows_out']} + {stats['pos_duplicates_removed']} + {stats['pos_rows_quarantined']}",
    )
    add(
        "Store net sales: clean source = warehouse (EUR 0.01)",
        abs(pos_clean.net_sales.sum() - wh.loc["Store", "net"]) < 0.01,
        f"{pos_clean.net_sales.sum():,.2f} vs {wh.loc['Store', 'net']:,.2f}",
    )
    add(
        "Online net sales: clean source = warehouse (EUR 0.01)",
        abs(eshop_sales.net_sales.sum() - wh.loc["Online", "net"]) < 0.01,
        f"{eshop_sales.net_sales.sum():,.2f} vs {wh.loc['Online', 'net']:,.2f}",
    )
    gross_lines = orders.net_sales.sum()
    fact_before_refunds = eshop_sales.net_sales.sum() + eshop_sales.returns.sum()
    add(
        "Online: order net sales = daily facts before refunds (EUR 0.01)",
        abs(gross_lines - fact_before_refunds) < 0.01,
        f"{gross_lines:,.2f} vs {fact_before_refunds:,.2f}",
    )
    add(
        "No duplicate keys in fact_sales_daily",
        pd.read_sql(
            "SELECT COUNT(*) n FROM (SELECT date, store_id, category, COUNT(*) c FROM fact_sales_daily GROUP BY 1,2,3 HAVING c > 1)",
            con,
        ).n[0]
        == 0,
        "date x store x category is unique",
    )
    add(
        "Every store row joins a weather row",
        pd.read_sql("SELECT COUNT(*) n FROM v_sales WHERE rain_day IS NULL", con).n[0] == 0,
        "weather complete for every city and day",
    )
    add(
        "Every sales date is in dim_date",
        pd.read_sql(
            "SELECT COUNT(*) n FROM fact_sales_daily f LEFT JOIN dim_date d ON d.date = f.date WHERE d.date IS NULL",
            con,
        ).n[0]
        == 0,
        "no orphan dates",
    )
    add(
        "All stores known",
        pd.read_sql(
            "SELECT COUNT(*) n FROM fact_sales_daily f LEFT JOIN dim_store s ON s.store_id = f.store_id WHERE f.channel = 'Store' AND s.store_id IS NULL",
            con,
        ).n[0]
        == 0,
        "store master complete",
    )
    add(
        "No test orders in revenue",
        pd.read_sql("SELECT COUNT(*) n FROM fact_orders WHERE order_id LIKE '%TEST%'", con).n[0] == 0,
        f"{stats['eshop_test_orders_removed']} removed",
    )
    add(
        "Gross margin within 20-80% every month",
        pd.read_sql(
            "SELECT COUNT(*) n FROM v_kpi_monthly WHERE channel='Total' AND (m2_gross_margin_pct < 20 OR m2_gross_margin_pct > 80)",
            con,
        ).n[0]
        == 0,
        "sanity range",
    )
    miss = missing_months(
        pd.read_sql("SELECT DISTINCT store_id, date FROM fact_sales_daily", con),
        pd.read_sql("SELECT store_id FROM dim_store", con).store_id,
    )
    add(
        "Every store and the web shop have sales in every month",
        not miss,
        "no month missing" if not miss else f"{len(miss)} missing, first: {miss[0][0]} {miss[0][1]}",
    )
    qn = stats["pos_rows_quarantined"]
    add(
        "Quarantined POS rows are 1% or less",
        quarantine_ok(stats["pos_rows_in"], qn),
        f"{qn} of {stats['pos_rows_in']} rows",
    )
    return out
