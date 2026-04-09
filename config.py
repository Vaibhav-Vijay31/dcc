"""
DCC Project Configuration
=========================
Centralized configuration for the Dynamic Currency Converter API.
"""

import os

# ─── Server Config ───────────────────────────────────────────────
HOST = os.getenv("DCC_HOST", "0.0.0.0")
PORT = int(os.getenv("DCC_PORT", 5050))
DEBUG = os.getenv("DCC_DEBUG", "true").lower() == "true"

# ─── BIN CSV Data File ───────────────────────────────────────────
BIN_CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "bin_list.csv")

# ─── Currency Exchange API ───────────────────────────────────────
# Frankfurter API – free, no auth, 160+ currencies
EXCHANGE_API_BASE = "https://api.frankfurter.dev/v2"
EXCHANGE_RATE_URL = f"{EXCHANGE_API_BASE}/rates"
EXCHANGE_PAIR_URL = f"{EXCHANGE_API_BASE}/rate"

# ─── Blocked Card Networks ──────────────────────────────────────
# Cards from these networks will be rejected
BLOCKED_BRANDS = {"MAESTRO", "AMEX", "AMERICAN EXPRESS", "RUPAY", "DINERS CLUB"}
BLOCKED_CATEGORIES = {"PREPAID"}

# ─── Allowed Card Networks ──────────────────────────────────────
ALLOWED_BRANDS = {"VISA", "MASTERCARD"}

# ─── DCC Markup (optional) ──────────────────────────────────────
# A small markup % added to the exchange rate (industry standard 2-3%)
DCC_MARKUP_PERCENT = float(os.getenv("DCC_MARKUP", "2.5"))

# ─── Cache TTL (seconds) ────────────────────────────────────────
EXCHANGE_RATE_CACHE_TTL = int(os.getenv("DCC_CACHE_TTL", "3600"))  # 1 hour
