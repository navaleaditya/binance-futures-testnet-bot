# Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing **MARKET**, **LIMIT**,
and **STOP_LIMIT** orders on Binance Futures Testnet.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance API wrapper (the only file that talks to python-binance)
    orders.py           # Order placement logic (dispatches to client.py)
    validators.py        # Input validation (raises ValidationError on bad input)
    logging_config.py    # Shared logger setup (console + rotating log file)
  cli.py                 # CLI entry point (argparse)
  requirements.txt
  .env.example
  README.md
  logs/                  # created automatically, contains trading_bot.log
```

**Design principle:** each layer only knows about the layer below it.
`cli.py` never imports the Binance SDK directly — it goes through
`orders.py` → `client.py`. This makes it easy to test, extend (e.g. add a
new order type), or swap the underlying API library later.

## 1. Setup

### 1.1 Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet handles auth).
3. Once logged in, go to **API Key** management and generate a new API
   key + secret. This testnet account starts with fake USDT you can trade
   with.

### 1.2 Clone / download this project and install dependencies

```bash
cd trading_bot
python3 -m venv .venv
source .venv/bin/activate      # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 1.3 Configure your API credentials

```bash
cp .env.example .env
```

Then edit `.env` and paste in your testnet API key and secret:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

The app loads these automatically via `python-dotenv` — you never need to
type your keys on the command line, and `.env` is git-ignored so it won't
accidentally get committed.

## 2. Running the bot

### Sanity check: view your testnet futures balance
```bash
python cli.py --balance
```

### Place a MARKET order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Place a STOP_LIMIT order (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
  --quantity 0.01 --price 64000 --stop-price 64500
```

### Example output
```
--- Order Request Summary ---
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.01
------------------------------

--- Order Response ---
  Order ID       : 123456789
  Status         : FILLED
  Symbol         : BTCUSDT
  Side / Type    : BUY / MARKET
  Executed Qty   : 0.01
  Orig Qty       : 0.01
  Avg Price      : 64230.10
----------------------

SUCCESS: order placed on Binance Futures Testnet.
```

### Invalid input example
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01
```
```
INVALID INPUT: 'price' is required for this order type.
```

## 3. Logging

Every API request, response, and error is logged to `logs/trading_bot.log`
(created automatically on first run), in addition to being printed to the
console at a higher level (INFO+ only, to keep the terminal readable).

Log format:
```
2026-07-15 10:32:04 | INFO     | trading_bot.client | Sending order request: {'symbol': 'BTCUSDT', ...}
2026-07-15 10:32:05 | INFO     | trading_bot.client | Order response received: {'orderId': 123456789, ...}
```

The log file rotates automatically once it exceeds ~2MB (keeps the last 5
files), so it won't grow unbounded during testing.

## 4. Error handling

The app catches and reports (rather than crashing on):
- **Invalid CLI input** — e.g. missing `--price` on a LIMIT order, a
  negative quantity, an unsupported `--side` value. Raised as
  `ValidationError` in `validators.py`.
- **Binance API errors** — e.g. insufficient testnet balance, invalid
  symbol, order below minimum notional. Raised as `BinanceClientError` in
  `client.py`.
- **Network / connection failures** — timeouts or unreachable host, also
  caught and wrapped as `BinanceClientError`.

In all cases the CLI prints a clear message and exits with a non-zero
status code, and the full error is logged with a stack-trace-friendly
message in `logs/trading_bot.log`.

## 5. Assumptions

- Binance Futures Testnet requires a GitHub-based login to generate API
  keys (this may change on Binance's side over time — check their docs
  if the flow looks different).
- Only USDT-margined (USDT-M) futures are targeted, matching the task
  scope. Coin-margined (COIN-M) futures use a different base URL and are
  out of scope here.
- Quantity and price precision (tick size / lot size) rules are enforced
  by Binance itself; the app does not pre-round values to a symbol's
  exact step size. If Binance rejects an order for precision reasons, the
  error message from the API is surfaced as-is via `BinanceClientError`.
- `STOP_LIMIT` is implemented as the bonus third order type, mapped to
  Binance Futures' `STOP` order type (price + stopPrice).
- The `--balance` flag is a convenience addition (not required by the
  spec) to make it easy to confirm testnet funds/credentials before
  placing real test orders.

