"""Walk-forward backtesting engine.

Simulates one-bar-forward long trades on BUY signals only (SELL/HOLD stay
flat, avoiding short-selling complexity). Every number produced here is
computed from the strategy's actual historical behavior — nothing is
preset, and there is no target win rate baked in anywhere.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from trading_app.strategies.base import Signal


@dataclass
class Trade:
    entry_date: pd.Timestamp
    exit_date: pd.Timestamp
    entry_price: float
    exit_price: float
    pnl_pct: float

    @property
    def win(self) -> bool:
        return self.pnl_pct > 0


@dataclass
class BacktestResult:
    ticker: str
    strategy_name: str
    trades: list[Trade] = field(default_factory=list)

    @property
    def num_trades(self) -> int:
        return len(self.trades)

    @property
    def win_rate(self) -> float | None:
        if not self.trades:
            return None
        return sum(1 for t in self.trades if t.win) / len(self.trades)

    @property
    def total_return_pct(self) -> float:
        equity = 1.0
        for t in self.trades:
            equity *= 1 + t.pnl_pct
        return equity - 1

    @property
    def max_drawdown_pct(self) -> float:
        equity = 1.0
        peak = 1.0
        max_dd = 0.0
        for t in self.trades:
            equity *= 1 + t.pnl_pct
            peak = max(peak, equity)
            max_dd = min(max_dd, (equity - peak) / peak)
        return max_dd

    def summary(self) -> str:
        if not self.trades:
            return (
                f"{self.strategy_name} on {self.ticker}: 0 trades taken over the "
                "test period — no win rate can be computed."
            )
        lines = [
            f"Strategy: {self.strategy_name}  Ticker: {self.ticker}",
            f"Trades taken: {self.num_trades}",
            f"Measured win rate: {self.win_rate:.1%}  (this is historical, not a guarantee)",
            f"Total return over period: {self.total_return_pct:.2%}",
            f"Max drawdown: {self.max_drawdown_pct:.2%}",
        ]
        if self.num_trades < 30:
            lines.append(
                "Warning: fewer than 30 trades — this win rate is not statistically reliable."
            )
        return "\n".join(lines)


class Backtester:
    def __init__(self, min_train_bars: int = 60, retrain_every: int = 20):
        self.min_train_bars = min_train_bars
        self.retrain_every = retrain_every

    def run(self, strategy, price_df: pd.DataFrame, ticker: str) -> BacktestResult:
        if len(price_df) <= self.min_train_bars + 1:
            raise ValueError(
                f"need more than {self.min_train_bars + 1} bars of history to backtest, "
                f"got {len(price_df)}"
            )
        result = BacktestResult(ticker=ticker, strategy_name=getattr(strategy, "name", "strategy"))
        can_fit = hasattr(strategy, "fit")

        for i in range(self.min_train_bars, len(price_df) - 1):
            train_slice = price_df.iloc[: i + 1]
            if can_fit and (i - self.min_train_bars) % self.retrain_every == 0:
                try:
                    strategy.fit(train_slice)
                except ValueError:
                    continue

            decision = strategy.decide(train_slice)
            if decision.signal != Signal.BUY:
                continue

            entry_date = price_df.index[i]
            exit_date = price_df.index[i + 1]
            entry_price = float(price_df["Close"].iloc[i])
            exit_price = float(price_df["Close"].iloc[i + 1])
            pnl_pct = (exit_price - entry_price) / entry_price
            result.trades.append(Trade(entry_date, exit_date, entry_price, exit_price, pnl_pct))

        return result
