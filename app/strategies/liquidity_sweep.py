"""LB-SWEEP-01: London Session Liquidity-Sweep Reversal Strategy.

Separately identifies false breakouts / stop runs beyond the Asian session range.
Triggers reversal entries when a candle wicks through Asian High/Low but closes
back inside the range during the 08:00-10:00 London window.
Results are strictly kept separate from LB-BO-01.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import pandas as pd

from .base import AsianRange, BaseStrategy, TradeSignal


class LiquiditySweepStrategy(BaseStrategy):
    """Implementation of LB-SWEEP-01: Liquidity sweep and mean-reversion reversal."""

    def __init__(self, config: Dict[str, Any]) -> None:
        super().__init__(strategy_id="LB-SWEEP-01", config=config)
        strat_cfg = config.get("strategy", config)
        sessions_cfg = config.get("sessions", config)

        self.sweep_buffer = float(strat_cfg.get("breakout_buffer_pips", 0.5)) * self.pip_size
        self.stop_buf = float(strat_cfg.get("stop_buffer_pips", 1.0)) * self.pip_size
        self.rr = float(strat_cfg.get("reward_risk", 2.0))

        entry_start_str = sessions_cfg.get("entry_start", "08:00")
        entry_end_str = sessions_cfg.get("entry_end", "10:00")
        self.entry_start = int(entry_start_str[:2]) * 60 + int(entry_start_str[3:])
        self.entry_end = int(entry_end_str[:2]) * 60 + int(entry_end_str[3:])

    def evaluate_day(
        self,
        day_bars: pd.DataFrame,
        asian_range: AsianRange,
        symbol: str,
    ) -> List[TradeSignal]:
        """Evaluates intraday bars for LB-SWEEP-01 false breakout reversal."""
        if not asian_range.is_valid:
            return []

        rh = asian_range.high
        rl = asian_range.low
        midpoint = asian_range.midpoint

        candidates = day_bars[
            (day_bars["minute"] >= self.entry_start) & (day_bars["minute"] < self.entry_end)
        ].copy()
        if candidates.empty:
            return []

        for idx, row in candidates.iterrows():
            high_p = float(row["high"])
            low_p = float(row["low"])
            close_p = float(row["close"])
            open_p = float(row["open"])

            # Bearish Sweep: price poked above Asian high by at least sweep_buffer,
            # but closed back below Asian high (liquidity grab of buy stops)
            bearish_sweep = (high_p >= rh + self.sweep_buffer) and (close_p < rh)

            # Bullish Sweep: price poked below Asian low by at least sweep_buffer,
            # but closed back above Asian low (liquidity grab of sell stops)
            bullish_sweep = (low_p <= rl - self.sweep_buffer) and (close_p > rl)

            if bearish_sweep:
                # Enter SHORT at bar close
                entry = close_p
                stop = high_p + self.stop_buf
                risk_price = stop - entry
                if risk_price <= 0:
                    continue
                target = entry - risk_price * self.rr
                return [
                    TradeSignal(
                        symbol=symbol,
                        strategy_id=self.strategy_id,
                        direction=-1,
                        signal_date=asian_range.date,
                        breakout_time=row["timestamp"],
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
                            "sweep_type": "bearish_buy_stop_run",
                            "sweep_distance_pips": round((high_p - rh) / self.pip_size, 2),
                            "asian_midpoint": midpoint,
                        }
                    )
                ]

            elif bullish_sweep:
                # Enter LONG at bar close
                entry = close_p
                stop = low_p - self.stop_buf
                risk_price = entry - stop
                if risk_price <= 0:
                    continue
                target = entry + risk_price * self.rr
                return [
                    TradeSignal(
                        symbol=symbol,
                        strategy_id=self.strategy_id,
                        direction=1,
                        signal_date=asian_range.date,
                        breakout_time=row["timestamp"],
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
                            "sweep_type": "bullish_sell_stop_run",
                            "sweep_distance_pips": round((rl - low_p) / self.pip_size, 2),
                            "asian_midpoint": midpoint,
                        }
                    )
                ]

        return []
