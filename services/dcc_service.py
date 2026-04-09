"""
DCC (Dynamic Currency Conversion) Service
==========================================
Orchestrates BIN lookup + currency conversion to provide
full DCC functionality for card transactions.
"""

from services.bin_lookup import BINLookupService
from services.currency_exchange import CurrencyExchangeService


class DCCService:
    """
    Core DCC engine.

    Flow:
    1. Extract BIN from card number
    2. Look up issuing country & home currency
    3. Compare with transaction (local) currency
    4. If different, offer DCC conversion
    5. If user opts in, return converted amount in home currency
    """

    def __init__(self):
        self.bin_service = BINLookupService()
        self.exchange_service = CurrencyExchangeService()

    def process_transaction(
        self,
        card_number: str,
        transaction_amount: float,
        transaction_currency: str,
        convert_to_home: bool = False,
    ) -> dict:
        """
        Process a DCC transaction.

        Args:
            card_number: Full card number (13-19 digits).
            transaction_amount: Amount in the local/transaction currency.
            transaction_currency: ISO 4217 code of the merchant's local currency.
            convert_to_home: If True, convert amount to cardholder's home currency.

        Returns:
            Complete DCC response with all relevant details.
        """
        transaction_currency = transaction_currency.upper().strip()

        # ── Step 1: BIN Lookup ────────────────────────────────────
        bin_result = self.bin_service.lookup(card_number)
        if not bin_result["success"]:
            return {
                "success": False,
                "error": bin_result["error"],
                "step": "bin_lookup",
            }

        bin_data = bin_result["data"]
        home_currency = bin_data["home_currency"]
        dcc_available = home_currency != transaction_currency

        # ── Step 2: Build Base Response ───────────────────────────
        response = {
            "success": True,
            "card_info": {
                "bin": bin_data["bin"],
                "brand": bin_data["brand"],
                "type": bin_data["type"],
                "category": bin_data["category"],
                "issuer": bin_data["issuer"],
                "issuing_country": bin_data["country"],
            },
            "transaction": {
                "local_currency": transaction_currency,
                "home_currency": home_currency,
                "amount": transaction_amount,
                "currency_used": transaction_currency,
                "dcc_available": dcc_available,
            },
        }

        # ── Step 3: Same Currency → No DCC Needed ────────────────
        if not dcc_available:
            response["transaction"]["message"] = (
                f"Card home currency ({home_currency}) matches transaction currency. "
                f"No DCC conversion needed."
            )
            response["transaction"]["final_amount"] = transaction_amount
            response["transaction"]["final_currency"] = transaction_currency
            return response

        # ── Step 4: DCC Available ─────────────────────────────────
        if convert_to_home:
            # User wants converted amount in home currency
            conversion = self.exchange_service.convert(
                amount=transaction_amount,
                from_currency=transaction_currency,
                to_currency=home_currency,
                apply_markup=True,
            )

            if not conversion["success"]:
                response["transaction"]["dcc_error"] = conversion["error"]
                response["transaction"]["message"] = (
                    "DCC conversion failed. Proceeding with local currency."
                )
                response["transaction"]["final_amount"] = transaction_amount
                response["transaction"]["final_currency"] = transaction_currency
                return response

            conv_data = conversion["data"]
            response["transaction"]["conversion"] = {
                "local_currency": transaction_currency,
                "home_currency": home_currency,
                "original_amount": transaction_amount,
                "converted_amount": conv_data["converted_amount"],
                "exchange_rate": conv_data["exchange_rate"],
                "conversion_rate": conv_data["effective_rate"],
                "markup_percent": conv_data["markup_percent"],
                "effective_rate": conv_data["effective_rate"],
            }
            response["transaction"]["final_amount"] = conv_data["converted_amount"]
            response["transaction"]["final_currency"] = home_currency
            response["transaction"]["currency_used"] = home_currency
            response["transaction"]["message"] = (
                f"Amount converted from {transaction_currency} {transaction_amount} "
                f"to {home_currency} {conv_data['converted_amount']} "
                f"(rate: {conv_data['effective_rate']}, "
                f"markup: {conv_data['markup_percent']}%)"
            )
        else:
            # User continues with local currency
            response["transaction"]["final_amount"] = transaction_amount
            response["transaction"]["final_currency"] = transaction_currency
            response["transaction"]["message"] = (
                f"DCC is available. Card was issued in {bin_data['country']['name']} "
                f"(home currency: {home_currency}). "
                f"Currently charging in {transaction_currency}. "
                f"Set 'convert_to_home: true' to see the amount in {home_currency}."
            )

            # Still fetch the rate for informational purposes
            conversion = self.exchange_service.convert(
                amount=transaction_amount,
                from_currency=transaction_currency,
                to_currency=home_currency,
                apply_markup=True,
            )
            if conversion["success"]:
                conv_data = conversion["data"]
                response["transaction"]["dcc_offer"] = {
                    "local_currency": transaction_currency,
                    "home_currency": home_currency,
                    "original_amount": transaction_amount,
                    "estimated_amount": conv_data["converted_amount"],
                    "exchange_rate": conv_data["exchange_rate"],
                    "conversion_rate": conv_data["effective_rate"],
                    "markup_percent": conv_data["markup_percent"],
                    "effective_rate": conv_data["effective_rate"],
                    "message": (
                        f"You can pay {conv_data['converted_amount']} {home_currency} "
                        f"instead of {transaction_amount} {transaction_currency}"
                    ),
                }

        return response

    def get_bin_info(self, card_number: str) -> dict:
        """Just get BIN info without any transaction."""
        return self.bin_service.lookup(card_number)

    def get_exchange_rate(
        self, from_currency: str, to_currency: str, amount: float = 1.0
    ) -> dict:
        """Get exchange rate between two currencies."""
        return self.exchange_service.convert(
            amount=amount,
            from_currency=from_currency,
            to_currency=to_currency,
            apply_markup=False,
        )
