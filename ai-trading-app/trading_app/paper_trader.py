"""Market-hours-gated paper (simulated, no real money) trading loop.

Only generates and logs a decision while the market is actually open. No
brokerage integration is included — this only maintains a local ledger of
what the strategy *would* have done, so real performance can be reviewed
honestly later instead of being asserted up front.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path

from trading_app.data_provider import get_history
from trading_app.market_hours import MarketHours


class Ledger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, entry: dict) -> None:
        with self.path.open("a") as f:
            f.write(json.dumps(entry, default=str) + "\n")


class PaperTrader:
    def __init__(
        self,
        strategy,
        ticker: str,
        ledger_path: str | Path = "data/ledger.jsonl",
        lookback_days: int = 120,
        market_hours: MarketHours | None = None,
    ):
        self.strategy = strategy
        self.ticker = ticker
        self.ledger = Ledger(ledger_path)
        self.lookback_days = lookback_days
        self.market_hours = market_hours or MarketHours()
        self._fitted = False

    def tick(self) -> dict:
        status = self.market_hours.status()
        if not status.is_open:
            entry = {
                "timestamp": datetime.now().isoformat(),
                "ticker": self.ticker,
                "market_open": False,
                "reason": status.reason,
                "next_open": self.market_hours.next_open().isoformat(),
            }
            self.ledger.append(entry)
            return entry

        start = (datetime.now() - timedelta(days=self.lookback_days)).strftime("%Y-%m-%d")
        price_df = get_history(self.ticker, start=start)

        if hasattr(self.strategy, "fit") and not self._fitted:
            self.strategy.fit(price_df)
            self._fitted = True

        decision = self.strategy.decide(price_df)
        entry = {
            "timestamp": datetime.now().isoformat(),
            "ticker": self.ticker,
            "market_open": True,
            "signal": decision.signal.value,
            "confidence": decision.confidence,
            "reason": decision.reason,
            "last_close": float(price_df["Close"].iloc[-1]),
        }
        self.ledger.append(entry)
        return entry

    def run(self, poll_seconds: int = 300, max_iterations: int | None = None) -> None:
        iterations = 0
        while max_iterations is None or iterations < max_iterations:
            entry = self.tick()
            print(entry)
            iterations += 1
            if max_iterations is not None and iterations >= max_iterations:
                break
            if not entry["market_open"]:
                next_open = self.market_hours.next_open()
                sleep_for = max(1, (next_open - datetime.now(tz=next_open.tzinfo)).total_seconds())
                time.sleep(min(sleep_for, poll_seconds))
            else:
                time.sleep(poll_seconds)
