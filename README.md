# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**. Built with a clear separation between the HTTP client layer, business logic, and CLI layer.

\---

## Project Structure

```
trading\_bot/
├── bot/
│   ├── \_\_init\_\_.py          # Package exports
│   ├── client.py            # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py            # Order placement logic
│   ├── validators.py        # Input validation (pure functions, no I/O)
│   └── logging\_config.py   # Rotating file + console logging setup
├── cli.py                   # CLI entry point (argparse)
├── logs/
│   └── trading\_bot.log      # Auto-created on first run
├── requirements.txt
└── README.md
```

\---

## Setup

### 1\. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **"API Key"** in the top navigation
4. Copy your **API Key** and **Secret Key** — the secret is only shown once

### 2\. Clone / Download the Project

```bash
git clone <your-repo-url>
cd trading\_bot
```

### 3\. Create a Virtual Environment (Recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# OR
.venv\\Scripts\\activate           # Windows
```

### 4\. Install Dependencies

```bash
pip install -r requirements.txt
```

Only one dependency: `requests`. No external trading libraries needed.

### 5\. Set Environment Variables

**Never hard-code credentials.** Export them in your shell:

```bash
export BINANCE\_API\_KEY="your\_testnet\_api\_key\_here"
export BINANCE\_API\_SECRET="your\_testnet\_api\_secret\_here"
```

On Windows (PowerShell):

```powershell
$env:BINANCE\_API\_KEY = "your\_testnet\_api\_key\_here"
$env:BINANCE\_API\_SECRET = "your\_testnet\_api\_secret\_here"
```

\---

## How to Run

All commands are run from the `trading\_bot/` directory.

### Place a MARKET Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Output:**

```
════════════════════════════════════════════════════
  BINANCE FUTURES TESTNET — ORDER REQUEST
════════════════════════════════════════════════════
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.001
════════════════════════════════════════════════════

────────────────────────────────────────────────────
  ORDER SUBMITTED SUCCESSFULLY
────────────────────────────────────────────────────
  Order ID    : 4751820193
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.001
  Status      : FILLED
  Executed    : 0.001
  Avg Price   : 64823.50
────────────────────────────────────────────────────
✔  Order placed successfully!
```

### Place a LIMIT Order (SELL)

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

A LIMIT SELL at $70,000. Status will be `NEW` (open order, waiting to fill).

### Place a MARKET Order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a STOP\_MARKET Order (Bonus order type)

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP\_MARKET --quantity 0.001 --stop-price 63000
```

Triggers a market BUY when BTC price hits $63,000.

### Custom Time-In-Force for LIMIT orders

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 62000 --time-in-force IOC
```

Options: `GTC` (Good Till Cancel, default), `IOC` (Immediate Or Cancel), `FOK` (Fill Or Kill).

\---

## Logging

Logs are written to `logs/trading\_bot.log` automatically (rotates at 5 MB, keeps 3 backups).

Log format:

```
YYYY-MM-DD HH:MM:SS | LEVEL    | module | message
```

* **DEBUG** level → every API request URL, parameters, and raw response body
* **INFO** level  → order summaries (what was placed, what came back)
* **ERROR** level → validation failures, API errors, network failures

View live logs:

```bash
tail -f logs/trading\_bot.log
```

\---

## Error Handling

|Error Type|Example|What Happens|
|-|-|-|
|Validation|`--side BUUY`|Prints: `Side 'BUUY' is invalid. Choose from: BUY, SELL.`|
|Validation|LIMIT with no `--price`|Prints: `Price is required for LIMIT orders.`|
|API Error|Insufficient margin|Prints: `Binance API error -2019: Margin is insufficient.`|
|Network|Timeout / DNS failure|Prints: `Network error — Request timed out after 10s.`|

All errors are also logged to `logs/trading\_bot.log` with full context.

\---

## Assumptions

1. **Testnet only** — the default base URL is `https://testnet.binancefuture.com`. Pass `--base-url` to override.
2. **One-way position mode** — orders use `positionSide=BOTH` (the default), not hedge mode.
3. **Minimum quantity** — Binance testnet enforces lot-size rules. For BTCUSDT, minimum quantity is 0.001 BTC. Check [exchange info](https://testnet.binancefuture.com/fapi/v1/exchangeInfo) for other symbols.
4. **Sufficient testnet balance** — you need testnet USDT in your futures wallet. The testnet provides free test funds via the UI.
5. **Credentials via env vars** — the app never accepts API keys as CLI flags to prevent accidental exposure in shell history.

\---

## Architecture Notes

```
cli.py  (parse args, print summaries, catch exceptions)
   │
   └── orders.py  (validate inputs, build params, format response)
         │
         └── client.py  (sign request, execute HTTP, log, raise typed errors)
```

Each layer has exactly one responsibility. Adding a new order type (e.g. OCO) means:

1. Add `"OCO"` to `validators.py`
2. Add parameter-building logic in `orders.py`
3. `client.py` and `cli.py` need zero changes

\---

## Running Tests (Optional)

```bash
python -m pytest tests/ -v    # if you add a tests/ directory
```

The validators module is pure-function and easy to unit-test without any network mocking.















### **Important Note on Binance API Infrastructure:**

The assignment brief requested using \[https://testnet.binancefuture.com](https://testnet.binancefuture.com) as the base URL. However, Binance recently overhauled their testnet infrastructure, deprecating the old standalone testnet site and migrating testnet operations to their integrated "Demo Trading" environment.



Because the old URL now forcibly redirects and drops API connections, I updated the base URL in bot/client.py to the new, active testnet endpoint: \[https://demo-fapi.binance.com](https://demo-fapi.binance.com). The bot successfully connects, authenticates, and places orders using this updated infrastructure.

