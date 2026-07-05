# AI-Assisted Trading App (Paper Trading Only)

An honest, market-hours-aware trading assistant. It generates BUY/SELL/HOLD
signals from either a technical-indicator ML model or an LLM, and measures
their real performance with a walk-forward backtester.

## No fixed "success rate"

There is no hardcoded or guaranteed accuracy anywhere in this codebase — not
85%, not 95%, not any number. Real trading strategies don't have a fixed win
rate: it depends on the strategy, the market regime, and the period tested.
Anything claiming a guaranteed win rate is misrepresenting how trading works.

Instead, `trading_app/backtester.py` walks forward through real historical
data, takes the trades the strategy actually would have taken, and reports
the **measured** win rate, return, and drawdown for that run — with a
warning if there aren't enough trades to trust the number.

This app only ever paper-trades (a local ledger of what the strategy *would*
have done). It has no brokerage integration and does not place real orders.

## Structure

- `trading_app/market_hours.py` — NYSE/Nasdaq hours, weekends, and the
  federal holiday calendar (incl. early-close days). Gates all trading.
- `trading_app/data_provider.py` — historical + latest price data via
  `yfinance`.
- `trading_app/indicators.py` — SMA/EMA/RSI/MACD feature engineering.
- `trading_app/strategies/technical_ml.py` — a `RandomForestClassifier`
  trained on indicator features to predict next-bar direction.
- `trading_app/strategies/llm_strategy.py` — asks Claude for a structured
  BUY/SELL/HOLD call from a summary of recent price action/indicators.
- `trading_app/backtester.py` — walk-forward simulation; reports real
  win rate/return/drawdown, never a preset number.
- `trading_app/paper_trader.py` — market-hours-gated loop that logs what
  the strategy would do, to a local JSONL ledger.
- `main.py` — CLI: `backtest` and `paper` subcommands.

## Install

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

For the LLM strategy, set `ANTHROPIC_API_KEY` in your environment.

## Run tests

```bash
./.venv/bin/python -m pytest tests -v
```

12 tests cover market-hours edge cases (weekends, holidays, before/after
open) and backtester math (win rate is computed from actual trades, never
fabricated — verified against synthetic all-up, all-down, and no-trade
price series).

## Usage

```bash
# Honest walk-forward backtest, prints the *measured* win rate
./.venv/bin/python main.py backtest --ticker AAPL --strategy technical_ml --start 2022-01-01

# LLM-based backtest (calls the Anthropic API once per retrain window)
./.venv/bin/python main.py backtest --ticker AAPL --strategy llm --start 2024-01-01

# Market-hours-gated paper trading loop, logs to data/ledger.jsonl
./.venv/bin/python main.py paper --ticker AAPL --strategy technical_ml --iterations 5
```

## Known limitation: network access to Yahoo Finance

`yfinance` was validated to work correctly against live data in an
unrestricted network environment. In network-restricted sandboxes (e.g.
behind a shared corporate/CI egress proxy), Yahoo Finance may rate-limit
(`429 Too Many Requests`) or reset connections that use browser
TLS-impersonation. `data_provider.py` already falls back to a plain
(non-impersonated) `curl_cffi` session when `HTTPS_PROXY` is set, which
fixes TLS resets — but a shared IP can still hit Yahoo's own rate limit. If
you see `YFRateLimitError`, retry from a non-shared IP, add a delay between
requests, or swap in another data source (Alpha Vantage, Polygon.io, IEX
Cloud, Alpaca Market Data) by replacing `get_history`/`get_latest_price` in
`trading_app/data_provider.py` — every other module only depends on that
function returning an OHLCV `DataFrame`.

## Extending to a real broker

To go from paper trading to live orders you'd wire `PaperTrader.tick()`'s
decision into a brokerage API (e.g. Alpaca, which has a first-class paper
trading endpoint) instead of just logging it. That's a deliberate, separate
step — not included here — since it starts moving real money.
