"""Shared strategy interface."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class StrategyDecision:
    signal: Signal
    confidence: float  # 0-1, the model's own confidence, not a guarantee
    reason: str
