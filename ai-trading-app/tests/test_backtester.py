import pandas as pd

from trading_app.backtester import Backtester, BacktestResult, Trade
from trading_app.strategies.base import Signal, StrategyDecision


class AlwaysBuyStrategy:
    name = "always_buy"

    def decide(self, price_df: pd.DataFrame) -> StrategyDecision:
        return StrategyDecision(Signal.BUY, 1.0, "always buy (test double)")


class AlwaysHoldStrategy:
    name = "always_hold"

    def decide(self, price_df: pd.DataFrame) -> StrategyDecision:
        return StrategyDecision(Signal.HOLD, 1.0, "always hold (test double)")


def _price_frame(closes: list[float]) -> pd.DataFrame:
    idx = pd.date_range("2024-01-01", periods=len(closes), freq="D")
    return pd.DataFrame({"Close": closes, "Open": closes, "High": closes, "Low": closes}, index=idx)


def test_win_rate_computed_from_trades_not_fabricated():
    trades = [
        Trade(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-02"), 100, 105, 0.05),
        Trade(pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03"), 105, 100, -0.0476),
        Trade(pd.Timestamp("2024-01-03"), pd.Timestamp("2024-01-04"), 100, 110, 0.10),
        Trade(pd.Timestamp("2024-01-04"), pd.Timestamp("2024-01-05"), 110, 108, -0.018),
    ]
    result = BacktestResult(ticker="TEST", strategy_name="dummy", trades=trades)
    assert result.num_trades == 4
    assert result.win_rate == 0.5  # exactly 2 of 4 trades were profitable


def test_no_trades_gives_none_win_rate_not_zero_or_hardcoded():
    result = BacktestResult(ticker="TEST", strategy_name="dummy", trades=[])
    assert result.win_rate is None
    assert "no win rate can be computed" in result.summary()


def test_rising_market_always_buy_wins_every_trade():
    closes = [100 + i for i in range(80)]  # strictly increasing
    price_df = _price_frame(closes)
    result = Backtester(min_train_bars=10, retrain_every=100).run(
        AlwaysBuyStrategy(), price_df, ticker="UP"
    )
    assert result.num_trades > 0
    assert result.win_rate == 1.0


def test_falling_market_always_buy_loses_every_trade():
    closes = [200 - i for i in range(80)]  # strictly decreasing
    price_df = _price_frame(closes)
    result = Backtester(min_train_bars=10, retrain_every=100).run(
        AlwaysBuyStrategy(), price_df, ticker="DOWN"
    )
    assert result.num_trades > 0
    assert result.win_rate == 0.0


def test_hold_strategy_takes_no_trades():
    closes = [100 + i for i in range(80)]
    price_df = _price_frame(closes)
    result = Backtester(min_train_bars=10, retrain_every=100).run(
        AlwaysHoldStrategy(), price_df, ticker="FLAT"
    )
    assert result.num_trades == 0
    assert result.win_rate is None
