"""
BIN Lookup Service
==================
Loads the BIN CSV into memory and provides lookup by card number.
Validates card brand, blocks Maestro / Amex / RuPay / Prepaid.
"""

import csv
import os
from config import BIN_CSV_PATH, BLOCKED_BRANDS, BLOCKED_CATEGORIES, ALLOWED_BRANDS


class BINLookupService:
    """In-memory BIN lookup backed by a CSV file."""

    def __init__(self, csv_path: str = BIN_CSV_PATH):
        self._bin_map: dict = {}
        self._load(csv_path)

    # ── Load CSV ──────────────────────────────────────────────────
    def _load(self, csv_path: str):
        """Parse the CSV and build a dict keyed by BIN (first 6 digits)."""
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"BIN CSV not found at: {csv_path}")

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                bin_number = row.get("bin", "").strip()
                if bin_number:
                    self._bin_map[bin_number] = {
                        "bin": bin_number,
                        "brand": row.get("brand", "").strip().upper(),
                        "type": row.get("type", "").strip().upper(),
                        "category": row.get("category", "").strip().upper(),
                        "issuer": row.get("issuer", "").strip(),
                        "country_name": row.get("country_name", "").strip(),
                        "country_code": row.get("country_code", "").strip().upper(),
                        "country_alpha3": row.get("country_alpha3", "").strip().upper(),
                        "currency_code": row.get("currency_code", "").strip().upper(),
                    }

        print(f"✅ Loaded {len(self._bin_map)} BIN entries from CSV")

    # ── Public API ────────────────────────────────────────────────
    def lookup(self, card_number: str) -> dict:
        """
        Look up a card number and return BIN info.

        Returns a dict with:
            - success: bool
            - data: BIN details (if success)
            - error: error message  (if failure)
        """
        # 1. Basic validation
        cleaned = card_number.replace(" ", "").replace("-", "")
        if not cleaned.isdigit():
            return {"success": False, "error": "Card number must contain only digits"}

        if len(cleaned) < 13 or len(cleaned) > 19:
            return {
                "success": False,
                "error": "Card number must be between 13 and 19 digits",
            }

        # 2. Extract BIN (first 6 digits)
        bin_prefix = cleaned[:6]

        # 3. Check if BIN exists in our database
        bin_info = self._bin_map.get(bin_prefix)
        if not bin_info:
            return {
                "success": False,
                "error": f"BIN {bin_prefix} not found in database. Card may be unsupported.",
            }

        # 4. Check for blocked brands
        brand = bin_info["brand"]
        if brand in BLOCKED_BRANDS:
            return {
                "success": False,
                "error": f"{brand} cards are not supported for DCC. "
                         f"Only Visa and Mastercard are accepted.",
            }

        if brand not in ALLOWED_BRANDS:
            return {
                "success": False,
                "error": f"Card network '{brand}' is not supported. "
                         f"Only Visa and Mastercard are accepted.",
            }

        # 5. Check for blocked categories (prepaid)
        category = bin_info["category"]
        if category in BLOCKED_CATEGORIES:
            return {
                "success": False,
                "error": "Prepaid cards are not supported for Dynamic Currency Conversion.",
            }

        # 6. Success
        return {
            "success": True,
            "data": {
                "bin": bin_info["bin"],
                "brand": bin_info["brand"],
                "type": bin_info["type"],
                "category": bin_info["category"],
                "issuer": bin_info["issuer"],
                "country": {
                    "name": bin_info["country_name"],
                    "code": bin_info["country_code"],
                    "alpha3": bin_info["country_alpha3"],
                },
                "home_currency": bin_info["currency_code"],
            },
        }

    def get_stats(self) -> dict:
        """Return statistics about loaded BIN data."""
        brands = {}
        countries = {}
        for info in self._bin_map.values():
            brand = info["brand"]
            country = info["country_name"]
            brands[brand] = brands.get(brand, 0) + 1
            countries[country] = countries.get(country, 0) + 1

        return {
            "total_bins": len(self._bin_map),
            "brands": brands,
            "countries_count": len(countries),
            "top_countries": dict(
                sorted(countries.items(), key=lambda x: x[1], reverse=True)[:10]
            ),
        }
