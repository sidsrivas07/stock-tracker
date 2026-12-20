# Stock Tracker

An educational Indian stock signal project. Phases 0–2 implement project setup, daily NSE price data, and a fake-money paper broker. There are no ML signals, backtester, or real-money orders yet.

Read PROJECT_BRIEF.md for the plan, AGENTS.md for working rules, and NOTES.md for progress.

## Setup and verification

Tested with Python 3.12 on macOS arm64. Python 3.11+ is required by the project; the recorded dependency snapshot has been tested on 3.12 only. The current project already has `.venv` and installed dependencies.

Run from `/Users/sid_sri04/Documents/Projects/Stock_Predic`:

```sh
source .venv/bin/activate
python scripts/check_setup.py
python -m pytest -q
python -m scripts.demo_paper
```

Activation selects the local Python environment. The setup checker checks the project files and paper-mode settings. Pytest runs offline tests with synthetic prices and fees, including transaction rollback and repeated-order safety. The demo creates a temporary fake-money account, buys and sells, prints the ledger, and removes only its own temporary files. It never uses real rates or market prices.

On a new machine, create the environment with `python3.12 -m venv .venv`, activate it, then run `python -m pip install -r requirements-lock.txt`. Do not create an environment over one you need to preserve. Pip downloads packages into the environment. `requirements.txt` pins direct dependencies; `requirements-lock.txt` records the full tested environment. New platforms/Python versions may need a reviewed dependency update. You can paste unfamiliar commands to Claude for a second opinion before running them.

## Phase 1: daily data

```sh
python -m scripts.download_prices --symbols RELIANCE.NS TCS.NS --start 2024-01-01 --end 2024-02-01 --plot
python -m scripts.download_prices --nifty50 --plot
```

These commands contact Yahoo through yfinance, write local data, and optionally save PNG charts. `--end` is exclusive. Without `--start`, the provider requests its maximum available history. The default end excludes today's unfinished daily bar. A failed symbol is reported, other symbols continue, and the command exits nonzero if any symbol failed. No fabricated fallback data is substituted. Failed validation saves the raw response and error in `data/rejected/`; each CLI run writes a JSON summary in `data/reports/`. Rejected histories do not enter the price database.

The second command first downloads the official current Nifty 50 membership CSV. Snapshots and source metadata are stored in `data/universe/`. It then fetches all 50 members. **Current members are not historical members**: historical backtests using this list have survivorship bias because stocks that left the index are missing. This dataset is for development until historical-universe assumptions are addressed.

- `src/data/provider.py`: replaceable provider interface; Yahoo adapter requests daily prices with automatic adjustment disabled and corporate actions retained.
- `src/data/prices.py`: sorting and strict validation of dates, finite positive prices, OHLC ranges, volume, and corporate actions. Rejects duplicate dates, missing values, and bad rows rather than silently fixing them. Missing sessions are not filled.
- `src/data/store.py`: SQLite latest-price table, ingest metadata, and immutable snapshots of each new ingest. Repeating downloads updates current rows without duplicates while retaining versioned history.
- `src/data/plot.py`: saves provider close and adjusted close charts to `data/charts/`.

```python
from src.data.store import PriceStore
store = PriceStore('data/market.sqlite3')
prices = store.load('RELIANCE.NS', start='2024-01-01', end='2024-02-01')
# Ingest IDs and timestamps are in SQLite's ingests table.
# frozen_prices = store.load_snapshot(ingest_id)
```

Price columns: open, high, low, close, adj_close, volume, dividends, splits. Yahoo provider OHLC may already reflect split adjustments; disabling automatic adjustment does not promise point-in-time unadjusted prices. Adjusted close can be revised later. Preserve the ingest ID for experiments and settle split/dividend treatment before backtesting. No exchange holiday calendar or gap diagnosis is implemented yet. Free provider availability and data completeness are not guaranteed.

Source references: [yfinance history API](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.history.html), [official current Nifty 50 CSV](https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv).

## Phase 2: paper broker

The broker holds fake INR cash and long positions (shares you own). Orders buy or sell positive whole-share quantities at a supplied later reference quote. Slippage means a simulated worse execution price. Fees are separate itemized charges. Money uses Decimal values and paise rounding, never binary floating-point inputs.

SQLite transactions update the wallet, positions, and order history together. A repeated identical order ID returns the recorded result without a second trade. Reusing an ID with different details raises an error. Insufficient cash or shares produces a logged rejection with no holdings/cash change. Malformed requests raise errors before reaching the order ledger. Reopening a database restores the account and checks starting cash/cost consistency.

Buy fees form part of the position's cost basis (money spent acquiring it). Partial sales allocate that cost proportionally; the final sale consumes the rounding remainder. Realized P&L is the profit or loss on sold shares after fees. Unrealized P&L is the marked value of remaining shares minus their remaining cost basis. Equity is cash plus marked holdings; marks exclude hypothetical future selling fees.

`src/broker/interface.py` defines the broker boundary. `PaperBroker` exposes `execute`, `snapshot`, `orders`, and `value`. `orders()` returns filled and rejected orders with timestamps, prices, fees, realized P&L, and resulting cash.

The real CLI is deliberately blocked until `config/costs.json` is verified. See `config/README.md` for units, fee bases, caps, effective dates, and supported calculation rules.

```sh
python -m scripts.paper_broker --initial-cash 10000 status
```

Currently this should report that cost rules must be verified. After configuration review, `order --help` documents all order fields. The CLI never sends an order to a real broker. For an immediately runnable example use `python -m scripts.demo_paper`.

Limitations: no leverage, shorting, limit orders, order queue, partial fills, volume/liquidity model, settlement delays, deposits/withdrawals, or automatic split/dividend accounting. The caller must supply a genuine later tradable quote; timestamps alone cannot detect a fabricated or inappropriate price. For daily strategies, use the next session's open after the signal, not the same bar's close. Backtester enforcement belongs to Phase 3. Broker timestamps must have timezones and execution must follow submission and never precede the last fill.

Have Claude review money logic and tests as a second opinion before relying on results. Passing unit tests is evidence about implemented accounting, not evidence that a strategy makes money.

## Working and session habits

The user runs all git/GitHub commands. Commits and pushes are deferred for this session. Check changes and avoid committing `.env`, keys, `.venv`, downloaded data, charts, or databases. `.gitignore` does not remove files already tracked by Git.

At the start of each session, read PROJECT_BRIEF.md, AGENTS.md, and NOTES.md. At the end, update verification results, decisions, commit status, and next steps. Phase 3 is the backtester with baseline strategies; first review execution timing and corporate-action assumptions.
