"""LB-BO-01: London Asian Range Breakout with Retest Confirmation.

v0.3.0 — Post-Audit Remediation:
  - Explicit five-state breakout lifecycle (AUD-04 fix).
  - Invalidation when price closes back inside or beyond opposite side of range.
  - Multiple breakout attempts within one session handled correctly.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import Any, Dict, List, Optional
import pandas as pd

from .base import AsianRange, BaseStrategy, TradeSignal


class BreakoutState(Enum):
    """Five-stage breakout lifecycle.

    Mathematical definitions:
        NONE                : No confirmed breakout yet this session.
        CONFIRMED           : M15 close > Asian_High + buffer  (long)
                              M15 close < Asian_Low  - buffer  (short)
                              AND body/range >= min_body_fraction.
        RETEST_ELIGIBLE     : breakout confirmed; subsequent bar evaluated for retest.
        INVALIDATED         : Price closes back inside range: close < Asian_High (long)
                              or close > Asian_Low (short).
                              OR price closes beyond opposite boundary: close < Asian_Low - buffer (long)
                              or close > Asian_High + buffer (short).
        SESSION_EXPIRED     : Entry window (08:00-10:00) has closed with no retest trade.
    """
    NONE = auto()
    CONFIRMED = auto()
    RETEST_ELIGIBLE = auto()
    INVALIDATED = auto()
    SESSION_EXPIRED = auto()


class BreakoutRetestStrategy(BaseStrategy):
    """Implementation of LB-BO-01: Asian range breakout confirmed by retest."""

    def __init__(self, config: Dict[str, Any]) -> None:
        super().__init__(strategy_id="LB-BO-01", config=config)
        strat_cfg = config.get("strategy", config)
        sessions_cfg = config.get("sessions", config)

        self.breakout_buf = float(strat_cfg.get("breakout_buffer_pips", 0.5)) * self.pip_size
        self.retest_tol = float(strat_cfg.get("retest_tolerance_pips", 2.0)) * self.pip_size
        self.stop_buf = float(strat_cfg.get("stop_buffer_pips", 1.0)) * self.pip_size
        self.min_body = float(strat_cfg.get("min_body_fraction", 0.55))
        self.rr = float(strat_cfg.get("reward_risk", 2.0))

        entry_start_str = sessions_cfg.get("entry_start", "08:00")
        entry_end_str = sessions_cfg.get("entry_end", "10:00")
        self.entry_start = int(entry_start_str[:2]) * 60 + int(entry_start_str[3:])
        self.entry_end = int(entry_end_str[:2]) * 60 + int(entry_end_str[3:])

    def _is_valid_breakout_candle(
        self, row: pd.Series, rh: float, rl: float
    ) -> Optional[int]:
        """Returns direction (+1 / -1) if candle is a valid breakout, else None."""
        candle_rng = float(row["high"] - row["low"])
        if candle_rng <= 0:
            return None
        body_ratio = abs(float(row["close"] - row["open"])) / candle_rng
        if body_ratio < self.min_body:
            return None
        if row["close"] > rh + self.breakout_buf:
            return 1
        if row["close"] < rl - self.breakout_buf:
            return -1
        return None

    def _is_invalidated(
        self, row: pd.Series, direction: int, rh: float, rl: float
    ) -> bool:
        """
        Invalidation conditions (AUD-04):
          Long breakout invalidated when close < Asian_High  (closes back inside range).
          Long breakout also invalidated when close < Asian_Low - buffer  (crosses opposite side).
          Short breakout invalidated when close > Asian_Low  (closes back inside range).
          Short breakout also invalidated when close > Asian_High + buffer (crosses opposite side).
        """
        c = float(row["close"])
        if direction == 1:
            return (c < rh) or (c < rl - self.breakout_buf)
        else:
            return (c > rl) or (c > rh + self.breakout_buf)

    def evaluate_day(
        self,
        day_bars: pd.DataFrame,
        asian_range: AsianRange,
        symbol: str,
    ) -> List[TradeSignal]:
        """Evaluates intraday bars for LB-BO-01 breakout + retest entry."""
        if not asian_range.is_valid:
            return []

        rh = asian_range.high
        rl = asian_range.low

        candidates = day_bars[
            (day_bars["minute"] >= self.entry_start) & (day_bars["minute"] < self.entry_end)
        ].reset_index(drop=True)
        if candidates.empty:
            return []

        state = BreakoutState.NONE
        direction: int = 0
        breakout_idx: Optional[int] = None

        for i, row in candidates.iterrows():
            # Transition: NONE -> CONFIRMED
            if state == BreakoutState.NONE:
                dir_found = self._is_valid_breakout_candle(row, rh, rl)
                if dir_found is not None:
                    state = BreakoutState.CONFIRMED
                    direction = dir_found
                    breakout_idx = i
                continue

            # Transition: CONFIRMED -> RETEST_ELIGIBLE
            # (The bar immediately after the breakout bar may now be checked)
            if state == BreakoutState.CONFIRMED:
                state = BreakoutState.RETEST_ELIGIBLE
                # Fall through intentionally to evaluate this bar as retest candidate

            # Transition checks from RETEST_ELIGIBLE
            if state == BreakoutState.RETEST_ELIGIBLE:
                # Check invalidation first
                if self._is_invalidated(row, direction, rh, rl):
                    state = BreakoutState.INVALIDATED
                    continue

                # Evaluate retest
                if direction == 1:
                    touched = row["low"] <= rh + self.retest_tol
                    confirmed = row["close"] > rh
                else:
                    touched = row["high"] >= rl - self.retest_tol
                    confirmed = row["close"] < rl

                if touched and confirmed:
                    # Build and return the trade signal
                    entry = float(row["close"])
                    if direction == 1:
                        stop = float(row["low"]) - self.stop_buf
                        risk_price = entry - stop
                    else:
                        stop = float(row["high"]) + self.stop_buf
                        risk_price = stop - entry
                    if risk_price <= 0:
                        continue
                    target = entry + direction * risk_price * self.rr

                    bo_row = candidates.loc[breakout_idx]
                    bo_rng = float(bo_row["high"] - bo_row["low"])
                    bo_body = abs(float(bo_row["close"] - bo_row["open"])) / bo_rng if bo_rng > 0 else 0.0

                    return [TradeSignal(
                        symbol=symbol,
                        strategy_id=self.strategy_id,
                        direction=direction,
                        signal_date=asian_range.date,
                        breakout_time=bo_row["timestamp"],
                        entry_time=row["timestamp"],
                        entry_price=entry,
                        stop_loss=stop,
                        take_profit=target,
                        risk_price=risk_price,
                        reward_risk_ratio=self.rr,
                        asian_high=rh,
                        asian_low=rl,
                        asian_range_pips=asian_range.range_pips,
                        context={
                            "breakout_body_ratio": round(bo_body, 4),
                            "retest_bar_minute": int(row["minute"]),
                            "risk_pips": round(risk_price / self.pip_size, 2),
                            "breakout_state": "RETEST_ELIGIBLE",
                        }
                    )]

            # Once INVALIDATED: allow a new breakout attempt to form
            if state == BreakoutState.INVALIDATED:
                dir_found = self._is_valid_breakout_candle(row, rh, rl)
                if dir_found is not None:
                    state = BreakoutState.CONFIRMED
                    direction = dir_found
                    breakout_idx = i

        return []
