"""
Dynamic Currency Converter — REST API
======================================
Flask-based API providing DCC services for card transactions.

Endpoints:
  POST /api/v1/dcc/process       – Process a DCC transaction
  POST /api/v1/dcc/bin-lookup    – Look up BIN info for a card
  GET  /api/v1/dcc/exchange-rate – Get exchange rate between currencies
  GET  /api/v1/dcc/currencies    – List supported currencies
  GET  /api/v1/dcc/stats         – BIN database statistics
  GET  /api/v1/health            – Health check
  GET  /                         – Interactive API dashboard
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from services.dcc_service import DCCService
from config import HOST, PORT, DEBUG
import os
import time

# ═══════════════════════════════════════════════════════════════════
# App Setup
# ═══════════════════════════════════════════════════════════════════
app = Flask(__name__, static_folder="static")
CORS(app)

# Initialize DCC service (loads BIN CSV on startup)
dcc = DCCService()
start_time = time.time()


# ═══════════════════════════════════════════════════════════════════
# API Routes
# ═══════════════════════════════════════════════════════════════════

@app.route("/")
def dashboard():
    """Serve the interactive dashboard."""
    return send_from_directory("static", "index.html")


@app.route("/api/v1/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    uptime = round(time.time() - start_time, 2)
    return jsonify({
        "status": "healthy",
        "service": "Dynamic Currency Converter API",
        "version": "1.0.0",
        "uptime_seconds": uptime,
    })


# ─── Process DCC Transaction ─────────────────────────────────────
@app.route("/api/v1/dcc/process", methods=["POST"])
def process_transaction():
    """
    Process a DCC transaction.

    Request Body (JSON):
    {
        "card_number": "4250010000001234",
        "amount": 100.00,
        "transaction_currency": "USD",
        "convert_to_home": false
    }

    - card_number: Full card number (13-19 digits)
    - amount: Transaction amount in local currency
    - transaction_currency: ISO 4217 code (e.g., "USD", "EUR", "GBP")
    - convert_to_home: (optional) If true, convert to cardholder's home currency
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body must be JSON"}), 400

    card_number = data.get("card_number", "")
    amount = data.get("amount")
    txn_currency = data.get("transaction_currency", "")
    convert_to_home = data.get("convert_to_home", False)

    # Validate required fields
    errors = []
    if not card_number:
        errors.append("'card_number' is required")
    if amount is None:
        errors.append("'amount' is required")
    elif not isinstance(amount, (int, float)) or amount <= 0:
        errors.append("'amount' must be a positive number")
    if not txn_currency:
        errors.append("'transaction_currency' is required")
    elif len(txn_currency) != 3:
        errors.append("'transaction_currency' must be a 3-letter ISO 4217 code")

    if errors:
        return jsonify({"success": False, "errors": errors}), 400

    # Process
    result = dcc.process_transaction(
        card_number=str(card_number).strip(),
        transaction_amount=float(amount),
        transaction_currency=txn_currency,
        convert_to_home=bool(convert_to_home),
    )

    status_code = 200 if result["success"] else 422
    return jsonify(result), status_code


# ─── BIN Lookup ──────────────────────────────────────────────────
@app.route("/api/v1/dcc/bin-lookup", methods=["POST"])
def bin_lookup():
    """
    Look up BIN information for a card number.

    Request Body (JSON):
    {
        "card_number": "4250010000001234"
    }
    """
    data = request.get_json()
    if not data or not data.get("card_number"):
        return jsonify({
            "success": False,
            "error": "'card_number' is required in request body",
        }), 400

    result = dcc.get_bin_info(str(data["card_number"]).strip())
    status_code = 200 if result["success"] else 422
    return jsonify(result), status_code


# ─── Exchange Rate ────────────────────────────────────────────────
@app.route("/api/v1/dcc/exchange-rate", methods=["GET"])
def exchange_rate():
    """
    Get exchange rate between two currencies.

    Query Params:
      from: Source currency (e.g., USD)
      to: Target currency (e.g., EUR)
      amount: (optional) Amount to convert (default: 1.0)

    Example: /api/v1/dcc/exchange-rate?from=USD&to=EUR&amount=100
    """
    from_currency = request.args.get("from", "")
    to_currency = request.args.get("to", "")
    amount = request.args.get("amount", "1.0")

    if not from_currency or not to_currency:
        return jsonify({
            "success": False,
            "error": "'from' and 'to' query parameters are required",
        }), 400

    try:
        amount = float(amount)
    except ValueError:
        return jsonify({
            "success": False,
            "error": "'amount' must be a valid number",
        }), 400

    result = dcc.get_exchange_rate(from_currency, to_currency, amount)
    status_code = 200 if result["success"] else 422
    return jsonify(result), status_code


# ─── Supported Currencies ────────────────────────────────────────
@app.route("/api/v1/dcc/currencies", methods=["GET"])
def currencies():
    """List all currencies supported by the exchange API."""
    result = dcc.exchange_service.get_supported_currencies()
    status_code = 200 if result["success"] else 500
    return jsonify(result), status_code


# ─── BIN Stats ────────────────────────────────────────────────────
@app.route("/api/v1/dcc/stats", methods=["GET"])
def stats():
    """Get BIN database statistics."""
    return jsonify({
        "success": True,
        "data": dcc.bin_service.get_stats(),
    })


# ═══════════════════════════════════════════════════════════════════
# Error Handlers
# ═══════════════════════════════════════════════════════════════════

@app.errorhandler(404)
def not_found(e):
    return jsonify({"success": False, "error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"success": False, "error": "Method not allowed"}), 405


@app.errorhandler(500)
def server_error(e):
    return jsonify({"success": False, "error": "Internal server error"}), 500


# ═══════════════════════════════════════════════════════════════════
# Run
# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  🌐 Dynamic Currency Converter API")
    print("  📌 Version 1.0.0")
    print(f"  🚀 Running on http://localhost:{PORT}")
    print("  📖 Dashboard: http://localhost:{PORT}/".format(PORT=PORT))
    print("=" * 60 + "\n")

    app.run(host=HOST, port=PORT, debug=DEBUG)
