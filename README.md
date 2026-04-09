# 🌐 DCC — Dynamic Currency Converter API

A full-featured **Dynamic Currency Conversion** (DCC) API that identifies a cardholder's home currency from their card number (BIN lookup) and offers real-time currency conversion for cross-border transactions.

## 🏗️ Architecture

```
DCC-Project/
├── app.py                  # Flask REST API (main entry point)
├── config.py               # Centralized configuration
├── requirements.txt        # Python dependencies
├── data/
│   └── bin_list.csv        # BIN database (270+ entries)
├── services/
│   ├── __init__.py
│   ├── bin_lookup.py       # BIN/IIN lookup service
│   ├── currency_exchange.py # Frankfurter API integration
│   └── dcc_service.py      # DCC orchestration layer
└── static/
    ├── index.html           # Interactive Dashboard
    ├── styles.css           # Premium dark theme
    └── app.js               # Client-side logic
```

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Run the server
python3 app.py

# 3. Open dashboard
open http://localhost:5050
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/dcc/process` | Process a DCC transaction |
| `POST` | `/api/v1/dcc/bin-lookup` | Look up BIN/card details |
| `GET`  | `/api/v1/dcc/exchange-rate` | Get exchange rate |
| `GET`  | `/api/v1/dcc/currencies` | List supported currencies |
| `GET`  | `/api/v1/dcc/stats` | BIN database statistics |
| `GET`  | `/api/v1/health` | Health check |

## 📋 Example Usage

### Process a DCC Transaction
```bash
curl -X POST http://localhost:5050/api/v1/dcc/process \
  -H "Content-Type: application/json" \
  -d '{
    "card_number": "4250010000001234",
    "amount": 100.00,
    "transaction_currency": "USD",
    "convert_to_home": false
  }'
```

### With Conversion Enabled
```bash
curl -X POST http://localhost:5050/api/v1/dcc/process \
  -H "Content-Type: application/json" \
  -d '{
    "card_number": "4250010000001234",
    "amount": 100.00,
    "transaction_currency": "USD",
    "convert_to_home": true
  }'
```

### BIN Lookup
```bash
curl -X POST http://localhost:5050/api/v1/dcc/bin-lookup \
  -H "Content-Type: application/json" \
  -d '{"card_number": "4250010000001234"}'
```

### Exchange Rate
```bash
curl "http://localhost:5050/api/v1/dcc/exchange-rate?from=USD&to=INR&amount=100"
```

## 🚫 Blocked Card Types

The following card types are **not supported** for DCC:
- **Maestro**
- **American Express (Amex)**
- **RuPay**
- **Prepaid Cards**
- **Diners Club**

Only **Visa** and **Mastercard** credit/debit cards are accepted.

## 💱 Currency Exchange

Powered by [Frankfurter API](https://frankfurter.dev) — free, no API key required, 160+ currencies supported.

A configurable DCC markup (default: 2.5%) is applied to converted amounts, which is the industry standard for DCC services.

## 📊 BIN Database

The BIN CSV file (`data/bin_list.csv`) contains 270+ entries covering:
- **Visa** and **Mastercard** networks
- **35+ countries** across all continents
- Issuing bank, card type, category, country, and currency information
