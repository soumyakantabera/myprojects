"""Reads the three sources as they are. The cleaning is in transform.py."""

import json
import time
import urllib.request
import urllib.parse
import pandas as pd
from . import config as C


def pos_files():
    return sorted(C.POS_DIR.glob("POS_vendite_*.csv"))


def read_pos():
    frames = []
    for f in pos_files():
        d = pd.read_csv(f, sep=";", dtype=str, encoding="utf-8")
        d["source_file"] = f.name
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def read_eshop():
    orders = []
    for f in sorted(C.ESHOP_DIR.glob("orders_*.json")):
        payload = json.load(open(f, encoding="utf-8"))
        for o in payload["orders"]:
            o["_source_file"] = f.name
            orders.append(o)
    return orders


def read_stores():
    return pd.read_csv(C.REF_DIR / "stores.csv")


def read_holidays():
    return pd.read_csv(C.REF_DIR / "holidays_IT_2024_2025.csv")


def fetch_weather(stores, log):
    """Daily precipitation and mean temperature per store city from Open-Meteo.
    If the site does not answer, the saved file of the city is used, and then the one of Milan."""
    out, start, end = [], f"{C.YEARS[0]}-01-01", f"{C.YEARS[-1]}-12-31"
    for city, g in stores.groupby("city"):
        lat, lon = float(g.lat.iloc[0]), float(g.lon.iloc[0])
        cache = C.CACHE_DIR / f"open_meteo_{city}_2024_2025.json"
        q = urllib.parse.urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "start_date": start,
                "end_date": end,
                "daily": "precipitation_sum,temperature_2m_mean",
                "timezone": "Europe/Rome",
            }
        )
        data, source = None, None
        try:
            if C.OFFLINE:
                raise RuntimeError("offline mode")
            with urllib.request.urlopen(f"{C.WEATHER_API}?{q}", timeout=30) as r:
                data = json.loads(r.read().decode())
            if "daily" not in data:
                raise ValueError(data.get("reason", "no daily data"))
            json.dump(data, open(cache, "w"))
            source = "api_live"
            time.sleep(1)  # short pause, the API is free
        except Exception as e:
            log.append(f"weather {city}: live call failed ({str(e)[:60]})")
            if cache.exists():
                data, source = json.load(open(cache)), "city_cache"
            else:
                data, source = (
                    json.load(open(C.CACHE_DIR / "open_meteo_Milano_2024_2025.json")),
                    "fallback_milano_cache",
                )
        d = pd.DataFrame(
            {
                "date": data["daily"]["time"],
                "precip_mm": data["daily"]["precipitation_sum"],
                "temp_c": data["daily"]["temperature_2m_mean"],
            }
        )
        d["city"], d["weather_source"] = city, source
        out.append(d)
        log.append(f"weather {city}: {source}")
    return pd.concat(out, ignore_index=True)
