"""Folders and business rules. To change a rule, change it here."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POS_DIR = ROOT / "data" / "pos_exports"
ESHOP_DIR = ROOT / "data" / "web_orders"
REF_DIR = ROOT / "data"
CACHE_DIR = ROOT / "data" / "weather"
DB = ROOT / "data" / "warehouse" / "ciclovia.db"
EXPORT_DIR = ROOT / "data" / "export"
LOG_DIR = ROOT / "data" / "logs"
YEARS = (2024, 2025)
WEATHER_API = "https://archive-api.open-meteo.com/v1/archive"  # free for non-commercial use, data CC BY 4.0
RAIN_MM = 1.0  # a rain day has at least 1 mm of precipitation
NET_TOLERANCE_EUR = 0.05  # POS rule: net = gross - discounts - returns
TEST_EMAIL_DOMAIN = "@ciclovia.test"
REVENUE_STATUSES = {"paid", "refunded"}  # cancelled and pending orders are not revenue
LFL_MIN_DAY_RATIO = 0.8  # a store-month is like-for-like only if trading days in both years are within 80%
ANOMALY_SHARE = 0.5  # a day is an exception if net sales < 50% of the same weekday's 8-week average
MARGIN_DROP_PTS = 5.0  # a category-month is an exception if its margin is 5 points under its 2024 average
LFL_ALERT = -0.10  # a store-month is an exception if like-for-like growth is below -10%
MAX_QUARANTINE_SHARE = 0.01  # stop the run if more than 1% of the POS rows cannot be used
# the saved weather is used, so every run gives the same figures. CICLOVIA_LIVE=1 asks Open-Meteo instead
OFFLINE = os.environ.get("CICLOVIA_LIVE") != "1"
