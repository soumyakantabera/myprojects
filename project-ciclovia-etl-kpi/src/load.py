"""Writes the clean tables to the SQLite database and creates the KPI views."""

import sqlite3
import pandas as pd
from . import config as C


def connect():
    C.DB.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(C.DB)


def create_schema(con):
    con.executescript((C.ROOT / "src" / "schema.sql").read_text())


def write(con, name, df):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object and len(df) and hasattr(df[c].iloc[0], "isoformat"):
            df[c] = df[c].astype(str)
    df.to_sql(name, con, if_exists="append", index=False)


def create_views(con):
    sql = (C.ROOT / "src" / "kpi_views.sql").read_text()
    for token in ("LFL_MIN_DAY_RATIO", "ANOMALY_SHARE", "MARGIN_DROP_PTS", "LFL_ALERT"):
        sql = sql.replace(":" + token, str(getattr(C, token)))
    con.executescript(sql)
