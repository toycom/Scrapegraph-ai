"""LLM-based signal generation.

Summarizes recent price action and indicator values into a compact prompt
and asks Claude to return a structured BUY/SELL/HOLD decision. Like the ML
strategy, this has no guaranteed accuracy — measure it with the backtester.
"""
from __future__ import annotations

import os

import pandas as pd

from trading_app.indicators import add_features
from trading_app.strategies.base import Signal, StrategyDecision

DECISION_TOOL = {
    "name": "record_trading_decision",
    "description": "Record a trading decision for the given ticker.",
    "input_schema": {
        "type": "object",
        "properties": {
            "signal": {"type": "string", "enum": ["BUY", "SELL", "HOLD"]},
            "confidence": {
                "type": "number",
                "description": "Model's own confidence in this call, 0.0-1.0.",
            },
            "reason": {"type": "string", "description": "One or two sentence rationale."},
        },
        "required": ["signal", "confidence", "reason"],
    },
}

SYSTEM_PROMPT = (
    "You are a cautious trading-signal assistant. You are given recent price "
    "action and technical indicators for one ticker. Respond ONLY by calling "
    "the record_trading_decision tool. Prefer HOLD when the evidence is mixed "
    "or thin. Never claim certainty; this is a probabilistic call, not a "
    "guarantee, and real markets can move against any signal."
)


class LLMStrategy:
    name = "llm"

    def __init__(self, ticker: str, client=None, model: str = "claude-sonnet-5"):
        if client is None:
            import anthropic

            client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        self.client = client
        self.model = model
        self.ticker = ticker

    def fit(self, price_df: pd.DataFrame) -> "LLMStrategy":
        """No training step; present for interface parity with ML strategies."""
        return self

    def _summarize(self, ticker: str, price_df: pd.DataFrame) -> str:
        feats = add_features(price_df).dropna().tail(10)
        if feats.empty:
            raise ValueError("not enough data to summarize for the LLM")
        latest = feats.iloc[-1]
        lines = [
            f"Ticker: {ticker}",
            f"Last close: {latest['Close']:.2f}",
            f"1-day return: {latest['return_1d']*100:.2f}%",
            f"SMA10/SMA30 ratio: {latest['sma_ratio']:.4f}",
            f"RSI(14): {latest['rsi_14']:.1f}",
            f"MACD hist: {latest['macd_hist']:.4f}",
            "Recent closes: " + ", ".join(f"{c:.2f}" for c in feats["Close"]),
        ]
        return "\n".join(lines)

    def decide(self, price_df: pd.DataFrame) -> StrategyDecision:
        summary = self._summarize(self.ticker, price_df)
        response = self.client.messages.create(
            model=self.model,
            max_tokens=300,
            system=SYSTEM_PROMPT,
            tools=[DECISION_TOOL],
            tool_choice={"type": "tool", "name": "record_trading_decision"},
            messages=[{"role": "user", "content": summary}],
        )
        for block in response.content:
            if block.type == "tool_use":
                data = block.input
                return StrategyDecision(
                    Signal(data["signal"]), float(data["confidence"]), data["reason"]
                )
        return StrategyDecision(Signal.HOLD, 0.0, "no structured response from model")
