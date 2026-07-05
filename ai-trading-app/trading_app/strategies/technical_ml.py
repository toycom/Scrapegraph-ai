"""Indicator-driven ML strategy.

Trains a classifier on engineered technical-indicator features to predict
whether the next bar's close will be higher than the current one. This is a
real, trainable model with no fixed or guaranteed accuracy — its measured
performance comes only from backtesting.Backtester.
"""
from __future__ import annotations

import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from trading_app.indicators import add_features
from trading_app.strategies.base import Signal, StrategyDecision

FEATURE_COLUMNS = [
    "sma_ratio",
    "rsi_14",
    "macd",
    "macd_signal",
    "macd_hist",
    "return_1d",
]

BUY_THRESHOLD = 0.55
SELL_THRESHOLD = 0.45


class TechnicalMLStrategy:
    name = "technical_ml"

    def __init__(self, model: RandomForestClassifier | None = None):
        self.model = model or RandomForestClassifier(
            n_estimators=200, max_depth=5, min_samples_leaf=10, random_state=42
        )
        self._fitted = False

    def _feature_frame(self, price_df: pd.DataFrame) -> pd.DataFrame:
        feats = add_features(price_df)
        return feats

    def fit(self, price_df: pd.DataFrame) -> "TechnicalMLStrategy":
        feats = self._feature_frame(price_df)
        feats["target_up"] = (feats["Close"].shift(-1) > feats["Close"]).astype(int)
        train = feats.dropna(subset=FEATURE_COLUMNS + ["target_up"])
        if len(train) < 30:
            raise ValueError("not enough historical data to train (need >= 30 clean rows)")
        self.model.fit(train[FEATURE_COLUMNS], train["target_up"])
        self._fitted = True
        return self

    def decide(self, price_df: pd.DataFrame) -> StrategyDecision:
        if not self._fitted:
            raise RuntimeError("call fit() with historical data before decide()")
        feats = self._feature_frame(price_df).dropna(subset=FEATURE_COLUMNS)
        if feats.empty:
            return StrategyDecision(Signal.HOLD, 0.0, "insufficient data for features")
        latest = feats.iloc[[-1]][FEATURE_COLUMNS]
        prob_up = float(self.model.predict_proba(latest)[0][1])
        if prob_up >= BUY_THRESHOLD:
            return StrategyDecision(Signal.BUY, prob_up, f"model predicts up-move, p={prob_up:.2f}")
        if prob_up <= SELL_THRESHOLD:
            return StrategyDecision(Signal.SELL, 1 - prob_up, f"model predicts down-move, p={prob_up:.2f}")
        return StrategyDecision(Signal.HOLD, abs(prob_up - 0.5) * 2, f"no clear edge, p={prob_up:.2f}")
