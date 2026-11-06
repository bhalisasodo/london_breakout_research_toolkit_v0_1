"""Base Strategy and Signal Abstractions.

Defines the core data structures and contract for all London Breakout variants.
Ensures session timezone consistency (Europe/London) and strict avoidance of lookahead bias.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


@dataclass
class AsianRange:
    """Represents the computed Asian session range for a given trading day."""
    date: date
    high: float
    low: float
    range_pips: float
    midpoint: float
    bar_count: int
    is_valid: bool


@dataclass
class TradeSignal:
    """Encapsulates a strategy entry signal with execution boundaries."""
    symbol: str
    strategy_id: str
    direction: int  # +1 for Long, -1 for Short
    signal_date: date
    breakout_time: Optional[pd.Timestamp]
    entry_time: pd.Timestamp
    entry_price: float
    stop_loss: float
    take_profit: float
    risk_price: float
    reward_risk_ratio: float
    asian_high: float
    asian_low: float
    asian_range_pips: float
    context: Dict[str, Any] = field(default_factory=dict)


class BaseStrategy(ABC):
    """Abstract base class for London session strategies."""

    def __init__(self, strategy_id: str, config: Dict[str, Any]) -> None:
        self.strategy_id = strategy_id
        self.config = config
        self.tz = config.get("timezone", "Europe/London")
        self.pip_size = float(config.get("strategy", {}).get("pip_size", config.get("pip_size", 0.0001)))

    def calculate_asian_range(self, day_bars: pd.DataFrame) -> Optional[AsianRange]:
        """Calculates Asian session range in London local time (00:00 - 07:00)."""
        if day_bars.empty:
            return None

        cfg_sessions = self.config.get("sessions", self.config)
        start_str = cfg_sessions.get("asian_start", "00:00")
        end_str = cfg_sessions.get("asian_end", "07:00")

        start_min = int(start_str[:2]) * 60 + int(start_str[3:])
        end_min = int(end_str[:2]) * 60 + int(end_str[3:])

        asian = day_bars[(day_bars["minute"] >= start_min) & (day_bars["minute"] < end_min)]
        if len(asian) < 4:  # At least 1 hour of bars
            return None

        rh = float(asian["high"].max())
        rl = float(asian["low"].min())
        if rh <= rl:
            return None

        range_pips = (rh - rl) / self.pip_size
        midpoint = (rh + rl) / 2.0

        # Check optional range filters
        strat_cfg = self.config.get("strategy", self.config)
        min_range = float(strat_cfg.get("min_asian_range_pips", 0.0))
        max_range = float(strat_cfg.get("max_asian_range_pips", 9999.0))
        is_valid = (min_range <= range_pips <= max_range)

        trade_date = day_bars["local"].iloc[0].date()
        return AsianRange(
            date=trade_date,
            high=rh,
            low=rl,
            range_pips=range_pips,
            midpoint=midpoint,
            bar_count=len(asian),
            is_valid=is_valid,
        )

    @abstractmethod
    def evaluate_day(
        self,
        day_bars: pd.DataFrame,
        asian_range: AsianRange,
        symbol: str,
    ) -> List[TradeSignal]:
        """Evaluates a single London trading day and returns any triggered signals."""
        pass
