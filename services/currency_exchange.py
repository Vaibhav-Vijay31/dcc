"""
Currency Exchange Service
=========================
Fetches live exchange rates from Frankfurter API (free, no key).
Provides conversion between any two supported currencies.
Includes in-memory caching to avoid excessive API calls.
"""

import time
import requests
from config import EXCHANGE_RATE_URL, EXCHANGE_PAIR_URL, DCC_MARKUP_PERCENT, EXCHANGE_RATE_CACHE_TTL


class CurrencyExchangeService:
    """Currency conversion powered by Frankfurter API."""

    def __init__(self):
        self._cache: dict = {}
        self._cache_ttl = EXCHANGE_RATE_CACHE_TTL

    # ── Core Conversion ───────────────────────────────────────────
    def convert(
        self,
        amount: float,
        from_currency: str,
        to_currency: str,
        apply_markup: bool = True,
    ) -> dict:
        """
        Convert an amount from one currency to another.

        Args:
            amount: The amount to convert.
            from_currency: Source currency (ISO 4217 code, e.g. 'USD').
            to_currency: Target currency (ISO 4217 code, e.g. 'EUR').
            apply_markup: Whether to apply the DCC markup.

        Returns:
            dict with conversion details or error.
        """
        from_currency = from_currency.upper().strip()
        to_currency = to_currency.upper().strip()

        # Same currency – no conversion needed
        if from_currency == to_currency:
            return {
                "success": True,
                "data": {
                    "from_currency": from_currency,
                    "to_currency": to_currency,
                    "original_amount": amount,
                    "exchange_rate": 1.0,
                    "markup_percent": 0,
                    "effective_rate": 1.0,
                    "converted_amount": round(amount, 2),
                    "same_currency": True,
                },
            }

        # Fetch rate
        rate_result = self._get_rate(from_currency, to_currency)
        if not rate_result["success"]:
            return rate_result

        base_rate = rate_result["rate"]

        # Apply markup
        markup = DCC_MARKUP_PERCENT if apply_markup else 0
        effective_rate = base_rate * (1 + markup / 100)
        converted = round(amount * effective_rate, 2)

        return {
            "success": True,
            "data": {
                "from_currency": from_currency,
                "to_currency": to_currency,
                "original_amount": amount,
                "exchange_rate": round(base_rate, 6),
                "markup_percent": markup,
                "effective_rate": round(effective_rate, 6),
                "converted_amount": converted,
                "same_currency": False,
            },
        }

    # ── Rate Fetching ─────────────────────────────────────────────
    def _get_rate(self, from_currency: str, to_currency: str) -> dict:
        """Fetch exchange rate, using cache when available."""
        cache_key = f"{from_currency}_{to_currency}"
        now = time.time()

        # Check cache
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            if now - cached["timestamp"] < self._cache_ttl:
                return {"success": True, "rate": cached["rate"]}

        # Fetch from API
        try:
            url = f"{EXCHANGE_PAIR_URL}/{from_currency}/{to_currency}"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                rate = data.get("rate") or data.get("rates", {}).get(to_currency)

                if rate is None:
                    # Fallback: try the rates endpoint
                    return self._get_rate_fallback(from_currency, to_currency)

                # Cache it
                self._cache[cache_key] = {"rate": float(rate), "timestamp": now}
                return {"success": True, "rate": float(rate)}
            else:
                # Try fallback
                return self._get_rate_fallback(from_currency, to_currency)

        except requests.RequestException as e:
            return {
                "success": False,
                "error": f"Failed to fetch exchange rate: {str(e)}",
            }

    def _get_rate_fallback(self, from_currency: str, to_currency: str) -> dict:
        """Fallback: use the /rates endpoint."""
        try:
            url = f"{EXCHANGE_RATE_URL}?base={from_currency}&quotes={to_currency}"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                # v2 returns an array of rate objects
                if isinstance(data, list) and len(data) > 0:
                    rates = data[0].get("rates", {})
                    rate = rates.get(to_currency)
                elif isinstance(data, dict):
                    rates = data.get("rates", {})
                    rate = rates.get(to_currency)
                else:
                    rate = None

                if rate is not None:
                    cache_key = f"{from_currency}_{to_currency}"
                    self._cache[cache_key] = {"rate": float(rate), "timestamp": time.time()}
                    return {"success": True, "rate": float(rate)}

                return {
                    "success": False,
                    "error": f"Currency pair {from_currency}/{to_currency} not supported",
                }
            else:
                return {
                    "success": False,
                    "error": f"Exchange API returned status {response.status_code}",
                }

        except requests.RequestException as e:
            return {
                "success": False,
                "error": f"Failed to fetch exchange rate: {str(e)}",
            }

    # ── Supported Currencies ──────────────────────────────────────
    def get_supported_currencies(self) -> dict:
        """Fetch list of all supported currencies from the API."""
        try:
            url = f"{EXCHANGE_RATE_URL.replace('/rates', '/currencies')}"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return {"success": True, "currencies": response.json()}
            return {"success": False, "error": "Failed to fetch currencies"}
        except requests.RequestException as e:
            return {"success": False, "error": str(e)}

    def clear_cache(self):
        """Clear the rate cache."""
        self._cache.clear()
        return {"success": True, "message": "Cache cleared"}
