# Dynamic Currency Converter (DCC) — How It Works

---

## 1. What is DCC?

**Dynamic Currency Conversion** is a financial service offered at the point of sale that allows an international cardholder to see the transaction amount in their **home currency** instead of the **local (merchant) currency**.

> **Example:** An Indian cardholder (home currency: INR) is shopping in the US (local currency: USD).  
> The merchant charges **$100 USD**. With DCC, the cardholder can choose to pay **₹9,484.32 INR** instead.

---

## 2. High-Level Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    CLIENT / POS SYSTEM                    │
│                                                          │
│  Sends: card_number, amount, transaction_currency,       │
│         convert_to_home (true/false)                     │
└──────────────────────┬───────────────────────────────────┘
                       │  POST /api/v1/dcc/process
                       ▼
┌──────────────────────────────────────────────────────────┐
│                     FLASK REST API                        │
│                      (app.py)                            │
│                                                          │
│  • Receives request payload                              │
│  • Validates required fields                             │
│  • Delegates to DCC Service                              │
└──────────────────────┬───────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────┐
│                    DCC SERVICE                            │
│               (services/dcc_service.py)                  │
│                                                          │
│  Orchestrates the full DCC flow:                         │
│                                                          │
│  Step 1 ──► BIN Lookup Service                           │
│  Step 2 ──► Compare home vs local currency               │
│  Step 3 ──► Currency Exchange Service (if needed)        │
│  Step 4 ──► Build & return response                      │
└──────────┬──────────────────────┬────────────────────────┘
           │                      │
           ▼                      ▼
┌────────────────────┐  ┌─────────────────────────┐
│  BIN LOOKUP SERVICE│  │ CURRENCY EXCHANGE SERVICE│
│  (bin_lookup.py)   │  │ (currency_exchange.py)   │
│                    │  │                          │
│  • Loads bin_list  │  │  • Calls Frankfurter API │
│    .csv on startup │  │  • Caches rates (1 hr)   │
│  • Extracts first  │  │  • Applies DCC markup    │
│    6 digits (BIN)  │  │    (2.5%)                │
│  • Returns issuer, │  │  • Returns converted     │
│    country, home   │  │    amount + rate          │
│    currency        │  │                          │
│  • Rejects blocked │  └─────────────────────────┘
│    card types      │
└────────────────────┘
```

---

## 3. Step-by-Step Transaction Flow

### Step 1 — Card Number Received

The client sends a POST request with the full card number (13–19 digits), transaction amount, and the merchant's local currency.

```json
{
  "card_number": "4250010000001234",
  "amount": 100.00,
  "transaction_currency": "USD",
  "convert_to_home": false
}
```

### Step 2 — BIN Extraction & Lookup

The system extracts the **BIN** (Bank Identification Number) — the **first 6 digits** of the card number.

```
Card Number:  4250010000001234
BIN:          425001
```

This BIN is looked up in the `data/bin_list.csv` file which is loaded into memory at server startup. The CSV contains 351+ entries mapping BINs to:

| Field | Value |
|-------|-------|
| BIN | 425001 |
| Brand | VISA |
| Type | CREDIT |
| Category | CLASSIC |
| Issuer | HDFC BANK |
| Country | INDIA (IN) |
| Home Currency | INR |

### Step 3 — Card Validation

Before proceeding, the system checks whether the card is **allowed**:

| Check | Rule |
|-------|------|
| ✅ Allowed Brands | Visa, Mastercard |
| ❌ Blocked Brands | Maestro, American Express (Amex), RuPay, Diners Club |
| ❌ Blocked Categories | Prepaid cards |
| ✅ Card Length | Must be 13–19 digits |
| ✅ Numeric Only | Only digits allowed (spaces/dashes stripped) |

If the card fails any check, the API returns an error:

```json
{
  "success": false,
  "error": "Prepaid cards are not supported for Dynamic Currency Conversion.",
  "step": "bin_lookup"
}
```

### Step 4 — Currency Comparison

The system compares the **home currency** (from BIN lookup) with the **local/transaction currency**:

```
Home Currency (from BIN):       INR  (India)
Local Currency (from merchant): USD  (United States)
                                ───
                                Different → DCC is available ✓
```

If both currencies are the **same**, DCC is not needed and the transaction proceeds normally:

```json
{
  "dcc_available": false,
  "message": "Card home currency (USD) matches transaction currency. No DCC conversion needed."
}
```

### Step 5 — Exchange Rate Fetch

When currencies differ, the system fetches the live exchange rate from the **Frankfurter API** (free, no API key, 160+ currencies, sourced from 40+ central banks).

```
API Call:  GET https://api.frankfurter.dev/v2/rate/USD/INR

Response:  1 USD = 92.53 INR  (base exchange rate)
```

### Step 6 — DCC Markup Applied

A **DCC markup of 2.5%** (industry standard) is applied on top of the base exchange rate:

```
Base Rate:      92.53
Markup:         2.5%
Effective Rate: 92.53 × 1.025 = 94.84325
```

> The markup percentage is configurable via `config.py` → `DCC_MARKUP_PERCENT`.

### Step 7 — Conversion & Response

Depending on the `convert_to_home` flag, one of two things happens:

#### Scenario A: `convert_to_home: false` (Default)

The transaction stays in **local currency**. The response includes a **DCC offer** showing what the cardholder would pay in their home currency:

```json
{
  "success": true,
  "transaction": {
    "local_currency": "USD",
    "home_currency": "INR",
    "amount": 100.00,
    "final_amount": 100.00,
    "final_currency": "USD",
    "dcc_available": true,
    "dcc_offer": {
      "local_currency": "USD",
      "home_currency": "INR",
      "original_amount": 100.00,
      "estimated_amount": 9484.32,
      "exchange_rate": 92.53,
      "conversion_rate": 94.84325,
      "markup_percent": 2.5,
      "message": "You can pay 9484.32 INR instead of 100.0 USD"
    }
  }
}
```

#### Scenario B: `convert_to_home: true`

The amount is **converted to the home currency**. The cardholder pays in INR:

```json
{
  "success": true,
  "transaction": {
    "local_currency": "USD",
    "home_currency": "INR",
    "amount": 100.00,
    "final_amount": 9484.32,
    "final_currency": "INR",
    "currency_used": "INR",
    "dcc_available": true,
    "conversion": {
      "local_currency": "USD",
      "home_currency": "INR",
      "original_amount": 100.00,
      "converted_amount": 9484.32,
      "exchange_rate": 92.53,
      "conversion_rate": 94.84325,
      "markup_percent": 2.5
    }
  }
}
```

---

## 4. Complete Flow Diagram

```
Card Number Received
        │
        ▼
  ┌─────────────┐
  │ Strip spaces │
  │ & dashes     │
  └──────┬──────┘
         │
         ▼
  ┌──────────────┐     ┌──────────────────────────┐
  │ Valid length? │─No─▶│ ERROR: Invalid card       │
  │ (13-19 digits)│     │ number length             │
  └──────┬───────┘     └──────────────────────────┘
         │ Yes
         ▼
  ┌──────────────┐
  │ Extract BIN  │
  │ (first 6     │
  │  digits)     │
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐     ┌──────────────────────────┐
  │ BIN found in │─No─▶│ ERROR: BIN not found in   │
  │ CSV database?│     │ database                  │
  └──────┬───────┘     └──────────────────────────┘
         │ Yes
         ▼
  ┌──────────────┐     ┌──────────────────────────┐
  │ Brand is     │─No─▶│ ERROR: Card network not   │
  │ Visa or MC?  │     │ supported (Amex/Maestro   │
  └──────┬───────┘     │ /RuPay blocked)           │
         │ Yes         └──────────────────────────┘
         ▼
  ┌──────────────┐     ┌──────────────────────────┐
  │ Is Prepaid?  │─Yes▶│ ERROR: Prepaid not        │
  │              │     │ supported for DCC          │
  └──────┬───────┘     └──────────────────────────┘
         │ No
         ▼
  ┌──────────────────┐
  │ Get home currency │
  │ from BIN data     │
  │ (e.g. INR)        │
  └──────┬───────────┘
         │
         ▼
  ┌──────────────────┐     ┌──────────────────────────┐
  │ Home currency =  │─Yes▶│ No DCC needed.            │
  │ Local currency?  │     │ Charge in local currency. │
  └──────┬───────────┘     └──────────────────────────┘
         │ No (DCC Available)
         ▼
  ┌──────────────────┐
  │ Fetch exchange   │
  │ rate from        │
  │ Frankfurter API  │
  └──────┬───────────┘
         │
         ▼
  ┌──────────────────┐
  │ Apply 2.5%       │
  │ DCC markup       │
  └──────┬───────────┘
         │
         ▼
  ┌────────────────────┐
  │ convert_to_home?   │
  ├── false ───────────┼──▶ Charge in LOCAL currency
  │                    │    + show DCC offer
  └── true ────────────┘──▶ Convert & charge in
                            HOME currency
```

---

## 5. Component Details

### 5.1 BIN Lookup Service (`services/bin_lookup.py`)

**Purpose:** Maps a card's BIN to its issuing bank, country, and home currency.

- Loads `data/bin_list.csv` into an in-memory Python dictionary on server startup
- Keyed by 6-digit BIN for O(1) lookup
- Returns: `bin`, `brand`, `type`, `category`, `issuer`, `country`, `home_currency`
- Validates card number format (length, digits only)
- Enforces card brand and category restrictions

**BIN CSV Structure:**

```
bin,brand,type,category,issuer,country_name,country_code,country_alpha3,currency_code
425001,VISA,CREDIT,CLASSIC,HDFC BANK,INDIA,IN,IND,INR
510000,MASTERCARD,CREDIT,STANDARD,CITIBANK,UNITED STATES,US,USA,USD
```

### 5.2 Currency Exchange Service (`services/currency_exchange.py`)

**Purpose:** Fetches live exchange rates and converts amounts between currencies.

- Uses **Frankfurter API** (`https://api.frankfurter.dev/v2/`)
- No API key required, free, open-source
- Sourced from **40+ central banks** covering **160+ currencies**
- **In-memory caching** with 1-hour TTL to avoid excessive API calls
- Fallback logic: tries `/rate/{from}/{to}` first, then falls back to `/rates?base=X&quotes=Y`
- Applies configurable DCC markup (default 2.5%)

**Cache Flow:**

```
Request for USD → INR rate
        │
        ▼
  ┌──────────────┐
  │ Rate cached   │─Yes──▶ Return cached rate
  │ & not expired?│         (< 1 hour old)
  └──────┬───────┘
         │ No
         ▼
  ┌──────────────┐
  │ Fetch from   │
  │ Frankfurter  │
  │ API          │
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │ Store in     │
  │ cache with   │──▶ Return fresh rate
  │ timestamp    │
  └──────────────┘
```

### 5.3 DCC Service (`services/dcc_service.py`)

**Purpose:** Orchestration layer that combines BIN lookup + currency exchange into the complete DCC flow.

- Calls BIN Lookup Service to identify the card
- Determines if DCC is applicable (home ≠ local currency)
- Calls Currency Exchange Service for conversion
- Builds the full response with all relevant metadata
- Handles errors gracefully (falls back to local currency on conversion failure)

---

## 6. API Endpoints Reference

### `POST /api/v1/dcc/process` — Main DCC Endpoint

The primary endpoint that processes a DCC transaction.

**Request:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `card_number` | string | ✅ | Full card number (13–19 digits) |
| `amount` | number | ✅ | Transaction amount in local currency |
| `transaction_currency` | string | ✅ | 3-letter ISO 4217 currency code |
| `convert_to_home` | boolean | ❌ | `true` = convert to home currency, `false` = stay in local (default) |

**Response Fields:**

| Field | Description |
|-------|-------------|
| `card_info.bin` | First 6 digits of the card |
| `card_info.brand` | VISA or MASTERCARD |
| `card_info.issuer` | Issuing bank name |
| `card_info.issuing_country` | Country object (name, code, alpha3) |
| `transaction.local_currency` | Merchant's transaction currency |
| `transaction.home_currency` | Cardholder's home currency (from BIN) |
| `transaction.dcc_available` | Whether DCC conversion is possible |
| `transaction.final_amount` | The amount the cardholder pays |
| `transaction.final_currency` | The currency the cardholder is charged in |
| `transaction.conversion` | Conversion details (when `convert_to_home: true`) |
| `transaction.dcc_offer` | DCC offer details (when `convert_to_home: false`) |

**Conversion/DCC Offer Fields:**

| Field | Description |
|-------|-------------|
| `local_currency` | The merchant's local currency |
| `home_currency` | The cardholder's home currency |
| `original_amount` | Original amount in local currency |
| `converted_amount` / `estimated_amount` | Amount in home currency |
| `exchange_rate` | Base exchange rate (no markup) |
| `conversion_rate` | Effective rate (with markup applied) |
| `markup_percent` | DCC markup percentage (2.5%) |

---

### `POST /api/v1/dcc/bin-lookup` — BIN Information

Returns card details from BIN without any transaction context.

**Request:** `{ "card_number": "4250010000001234" }`

---

### `GET /api/v1/dcc/exchange-rate` — Exchange Rate

Returns the live exchange rate between two currencies.

**Query params:** `?from=USD&to=INR&amount=100`

---

### `GET /api/v1/dcc/currencies` — Supported Currencies

Lists all 160+ currencies supported by the exchange API.

---

### `GET /api/v1/dcc/stats` — BIN Statistics

Returns database stats: total BINs, countries covered, card networks.

---

### `GET /api/v1/health` — Health Check

Returns server status and uptime.

---

## 7. Configuration (`config.py`)

| Setting | Default | Description |
|---------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `5050` | Server port |
| `DEBUG` | `true` | Flask debug mode |
| `DCC_MARKUP_PERCENT` | `2.5` | Markup applied to exchange rate |
| `EXCHANGE_RATE_CACHE_TTL` | `3600` | Cache TTL in seconds (1 hour) |
| `BLOCKED_BRANDS` | Maestro, Amex, RuPay, Diners Club | Rejected card networks |
| `BLOCKED_CATEGORIES` | Prepaid | Rejected card categories |
| `ALLOWED_BRANDS` | Visa, Mastercard | Accepted card networks |

All settings can be overridden via environment variables:

```bash
DCC_PORT=8080 DCC_MARKUP=3.0 python3 app.py
```

---

## 8. Running the Project

```bash
# Navigate to project
cd /Users/vaibhav/Downloads/DCC-Project

# Activate virtual environment
source venv/bin/activate

# Start the server
python3 app.py

# Open the dashboard
open http://localhost:5050
```

---

## 9. Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **API Framework** | Flask (Python) | REST API endpoints |
| **Exchange Rates** | Frankfurter API | Live rates from 40+ central banks |
| **BIN Database** | CSV (351 entries) | Card → country/currency mapping |
| **Frontend** | HTML + CSS + JS | Interactive dashboard |
| **Design** | Dark theme, glassmorphism | Premium UI |
| **CORS** | flask-cors | Cross-origin support |
| **HTTP Client** | requests | API calls to Frankfurter |
