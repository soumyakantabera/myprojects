"""Ciclovia ETL: python run_all.py
Extract the 3 sources > transform and validate > load the SQLite warehouse > build 10 KPI views > export for Power BI.
Writes logs/run_log.csv (seconds per step) and logs/validation_report.md. Fictional company, synthetic data."""
import time, datetime as dt, sys
import pandas as pd
from src import config as C, extract, transform, load, validate

def main():
    t_all = time.time(); steps = []; notes = []
    def step(name, fn):
        t = time.time(); r = fn(); steps.append((name, round(time.time() - t, 2))); return r
    stores = extract.read_stores()
    pos_raw = step("extract POS exports", extract.read_pos)
    orders_raw = step("extract e-shop API export", extract.read_eshop)
    weather_raw = step("extract weather API", lambda: extract.fetch_weather(stores, notes))
    pos, pos_q, s1 = step("transform POS", lambda: transform.clean_pos(pos_raw, stores))
    eshop, orders, s2 = step("transform e-shop", lambda: transform.clean_eshop(orders_raw))
    weather = transform.build_weather(weather_raw); dim_date = transform.build_dim_date(extract.read_holidays(), weather)
    con = load.connect(); load.create_schema(con)
    def do_load():
        load.write(con, "dim_date", dim_date); load.write(con, "dim_store", stores)
        load.write(con, "fact_sales_daily", pd.concat([pos, eshop], ignore_index=True)); load.write(con, "fact_orders", orders)
        load.write(con, "fact_weather", weather[["date", "city", "precip_mm", "temp_c", "rain_day", "weather_source"]])
        load.write(con, "dq_quarantine", pos_q); load.create_views(con); con.commit()
    step("load warehouse and views", do_load)
    stats = {**s1, **s2}
    checks = step("validate", lambda: validate.run(con, pos_raw, pos, pos_q, eshop, orders, stats, weather))
    C.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    def export():
        for v in ("v_kpi_monthly", "v_kpi_annual", "v_store_day", "v_rain_effect", "v_lfl_store_month", "v_exceptions", "v_cat_margin"):
            pd.read_sql(f"SELECT * FROM {v}", con).to_csv(C.EXPORT_DIR / f"{v}.csv", index=False)
        pd.read_sql("SELECT f.*, d.month_key, d.year FROM fact_sales_daily f JOIN dim_date d ON d.date = f.date", con).to_csv(C.EXPORT_DIR / "fact_sales_daily.csv", index=False)
        for t in ("dim_store", "dim_date", "fact_weather", "fact_orders"): pd.read_sql(f"SELECT * FROM {t}", con).to_csv(C.EXPORT_DIR / f"{t}.csv", index=False)
    step("export for Power BI", export)
    total = round(time.time() - t_all, 2); run_at = dt.datetime.now().isoformat(timespec="seconds")
    C.LOG_DIR.mkdir(exist_ok=True)
    log = pd.DataFrame(steps + [("TOTAL", total)], columns=["step", "seconds"]); log.insert(0, "run_at", run_at)
    log.to_csv(C.LOG_DIR / "run_log.csv", mode="a", header=not (C.LOG_DIR / "run_log.csv").exists(), index=False)
    pd.DataFrame([(run_at, s, sec, "") for s, sec in steps], columns=["run_at", "step", "seconds", "note"]).to_sql("etl_run_log", con, if_exists="append", index=False)
    ok = sum(c[1] for c in checks)
    rep = [f"# Validation report - run {run_at}", "", f"Pipeline time: {total} seconds", "", "## Data quality actions", ""]
    rep += [f"- {k.replace('_', ' ')}: {v}" for k, v in stats.items()] + [f"- {n}" for n in notes] + ["", f"## Reconciliation and rules: {ok}/{len(checks)} passed", "", "| Check | Result | Detail |", "|---|---|---|"]
    rep += [f"| {n} | {'PASS' if o else 'FAIL'} | {d} |" for n, o, d in checks]
    (C.LOG_DIR / "validation_report.md").write_text("\n".join(rep) + "\n")
    print(f"done in {total}s | checks {ok}/{len(checks)} | quarantined {stats['pos_rows_quarantined']} | duplicates {stats['pos_duplicates_removed']} POS, {stats['eshop_duplicate_events_removed']} web events")
    return 0 if ok == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
