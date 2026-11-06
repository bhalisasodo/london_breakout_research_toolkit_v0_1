"""Post-Audit Remediation Regression Tests.

Covers Tasks 2–4 of the post-audit remediation:
  - Breakout lifecycle state machine (AUD-04)
  - max_holding_hours enforcement (AUD-05)
  - Stop-loss gap execution verification (AUD-03)
"""

from datetime import datetime, timedelta, timezone
import pandas as pd
import pytz
import pytest

from app.backtesting.engine import BacktestEngine
from app.strategies.breakout_retest import BreakoutRetestStrategy, BreakoutState
from app.strategies.base import AsianRange


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _base_config() -> dict:
    return {
        "timezone": "Europe/London",
        "sessions": {
            "asian_start": "00:00", "asian_end": "07:00",
            "entry_start": "08:00", "entry_end": "10:00",
            "force_flat_time": "16:00",
        },
        "strategy": {
            "pip_size": 0.0001,
            "breakout_buffer_pips": 0.5,
            "retest_tolerance_pips": 2.0,
            "stop_buffer_pips": 1.0,
            "min_body_fraction": 0.55,
            "reward_risk": 2.0,
            "max_holding_hours": 8.0,
        },
        "costs": {"round_trip_cost_pips": 1.0, "commission_per_lot_usd": 6.0, "slippage_pips": 0.0},
    }


def _asian_range() -> AsianRange:
    return AsianRange(
        date=datetime(2024, 1, 15).date(),
        high=1.08500,
        low=1.08200,
        range_pips=30.0,
        midpoint=1.08350,
        bar_count=28,
        is_valid=True,
    )


def _make_bar(ts_utc: str, open_: float, high: float, low: float, close: float) -> dict:
    tz = pytz.timezone("Europe/London")
    # pd.Timestamp already parses "+00:00" strings as tz-aware; use tz_convert not tz_localize.
    ts = pd.Timestamp(ts_utc)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    local = ts.tz_convert(tz)
    return {
        "timestamp": ts,
        "local": local,
        "minute": int(local.hour) * 60 + int(local.minute),
        "open": open_, "high": high, "low": low, "close": close,
    }


def _asian_session_bars() -> list:
    """28 bars covering 00:00–06:45 UTC (== London local in winter)."""
    bars = []
    for h in range(7):
        for m in (0, 15, 30, 45):
            bars.append(_make_bar(f"2024-01-15 {h:02d}:{m:02d}:00+00:00", 1.0830, 1.0850, 1.0820, 1.0835))
    return bars


# ─────────────────────────────────────────────────────────────────────────────
# Task 2: Breakout State Invalidation
# ─────────────────────────────────────────────────────────────────────────────

class TestBreakoutStateInvalidation:
    def _strat(self):
        return BreakoutRetestStrategy(config=_base_config())

    def test_no_signal_when_invalidated_by_close_inside_range(self):
        """When close re-enters range after breakout, no retest signal should fire."""
        strat = self._strat()
        ar = _asian_range()
        bars = [
            _make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0845, 1.0830, 1.0840),
            # Breakout bar: close > 1.08505
            _make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860),
            # Next bar closes BACK INSIDE range (< 1.08500) → INVALIDATED
            _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0865, 1.0830, 1.0470),
            # Potential retest shape but state is INVALIDATED
            _make_bar("2024-01-15 08:45+00:00", 1.0470, 1.0510, 1.0460, 1.0490),
        ]
        df = pd.DataFrame(bars)
        signals = strat.evaluate_day(df, ar, symbol="EURUSD")
        assert len(signals) == 0, "No signal when breakout invalidated by close inside range"

    def test_no_signal_when_invalidated_by_opposite_boundary(self):
        """When close goes beyond opposite boundary, breakout is invalidated."""
        strat = self._strat()
        ar = _asian_range()
        bars = [
            _make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0845, 1.0830, 1.0840),
            # Long breakout: close > 1.08505
            _make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860),
            # Close BELOW asian_low - buffer (1.08200 - 0.00005 = 1.08195) → INVALIDATED
            _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0865, 1.0810, 1.0815),
            # Would-be retest shape
            _make_bar("2024-01-15 08:45+00:00", 1.0820, 1.0860, 1.0810, 1.0855),
        ]
        df = pd.DataFrame(bars)
        signals = strat.evaluate_day(df, ar, symbol="EURUSD")
        assert len(signals) == 0, "No signal when breakout invalidated by cross to opposite side"

    def test_new_breakout_after_invalidation_produces_signal(self):
        """After invalidation, a fresh breakout attempt should restart the lifecycle."""
        strat = self._strat()
        ar = _asian_range()
        bars = [
            _make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0845, 1.0830, 1.0840),
            # First breakout: close > 1.08505
            _make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860),
            # Invalidation: close < 1.08500
            _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0865, 1.0830, 1.0480),
            # Second breakout attempt: close > 1.08505 with strong body
            _make_bar("2024-01-15 08:45+00:00", 1.0480, 1.0880, 1.0475, 1.0870),
            # Retest: low touches 1.08505, closes above
            _make_bar("2024-01-15 09:00+00:00", 1.0870, 1.0875, 1.0850, 1.0862),
        ]
        df = pd.DataFrame(bars)
        signals = strat.evaluate_day(df, ar, symbol="EURUSD")
        assert len(signals) == 1, "New breakout after invalidation should produce signal"
        assert signals[0].direction == 1

    def test_no_retest_after_session_expires(self):
        """No entry after 10:00 London window close (session expired)."""
        strat = self._strat()
        ar = _asian_range()
        bars = [
            _make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860),
            # Retest AFTER 10:00 → should not trigger
            _make_bar("2024-01-15 10:15+00:00", 1.0860, 1.0865, 1.0848, 1.0858),
        ]
        df = pd.DataFrame(bars)
        signals = strat.evaluate_day(df, ar, symbol="EURUSD")
        assert len(signals) == 0, "Session expired — no entry after 10:00"

    def test_session_expires_without_retest_no_signal(self):
        """Breakout confirmed but no retest materialises before 10:00."""
        strat = self._strat()
        ar = _asian_range()
        bars = [
            _make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860),
            # Next bars race away — never dip back to retest level
            _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0890, 1.0858, 1.0888),
            _make_bar("2024-01-15 08:45+00:00", 1.0888, 1.0910, 1.0885, 1.0908),
        ]
        df = pd.DataFrame(bars)
        signals = strat.evaluate_day(df, ar, symbol="EURUSD")
        assert len(signals) == 0, "No signal without valid retest candle"


# ─────────────────────────────────────────────────────────────────────────────
# Task 3: Maximum Holding Period
# ─────────────────────────────────────────────────────────────────────────────

class TestMaxHoldingPeriod:
    def _build_day_df_with_long_trade(self, hold_hours: float = 8.0) -> tuple:
        """Construct a minimal day where trade enters at 08:30 and needs force-close."""
        config = _base_config()
        config["strategy"]["max_holding_hours"] = hold_hours
        engine = BacktestEngine(config=config)
        strat = BreakoutRetestStrategy(config=config)

        bars = []
        # Asian session
        for h in range(7):
            for m in (0, 15, 30, 45):
                bars.append(_make_bar(f"2024-01-15 {h:02d}:{m:02d}+00:00", 1.0830, 1.0850, 1.0820, 1.0835))
        # Breakout at 08:15
        bars.append(_make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0845, 1.0830, 1.0840))
        bars.append(_make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860))
        # Retest at 08:30 → entry
        bars.append(_make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0862, 1.0850, 1.0855))
        # Bars that neither stop-out nor take-profit (price hovers)
        for h in range(9, 20):
            for m in (0, 15, 30, 45):
                bars.append(_make_bar(f"2024-01-15 {h:02d}:{m:02d}+00:00", 1.0855, 1.0858, 1.0853, 1.0855))
        df = pd.DataFrame(bars)
        return engine, strat, df

    def test_max_holding_exits_before_1600(self):
        """With hold_hours=4, trade must close at 12:30 (08:30 + 4h), before 16:00 cutoff."""
        engine, strat, df = self._build_day_df_with_long_trade(hold_hours=4.0)
        trades_df, summary = engine.run(df, strat, symbol="EURUSD")
        assert len(trades_df) == 1
        trade = trades_df.iloc[0]
        assert trade["exit_reason"] == "max_holding_period"
        # Exit should be at or around 12:30 UTC (08:30 entry + 4h)
        exit_ts = pd.Timestamp(trade["exit_time"])
        assert exit_ts.hour == 12
        assert exit_ts.minute == 30

    def test_1600_cutoff_before_max_holding(self):
        """With hold_hours=24, 16:00 London cutoff takes precedence."""
        engine, strat, df = self._build_day_df_with_long_trade(hold_hours=24.0)
        trades_df, summary = engine.run(df, strat, symbol="EURUSD")
        assert len(trades_df) == 1
        trade = trades_df.iloc[0]
        assert trade["exit_reason"] == "time_exit_1600"

    def test_exit_reason_recorded_in_trade_log(self):
        """Verifies max_holding_period is correctly captured in exit_reason column."""
        engine, strat, df = self._build_day_df_with_long_trade(hold_hours=1.0)
        trades_df, _ = engine.run(df, strat, symbol="EURUSD")
        assert "exit_reason" in trades_df.columns
        assert any(r == "max_holding_period" for r in trades_df["exit_reason"])


# ─────────────────────────────────────────────────────────────────────────────
# Task 4: Stop-Loss Gap Execution Verification
# ─────────────────────────────────────────────────────────────────────────────

class TestStopLossGapExecution:
    def _make_simple_trade_df(self, entry_bar: dict, exit_bar: dict) -> pd.DataFrame:
        """Build a minimal dataframe with Asian + breakout + retest + one exit bar."""
        bars = _asian_session_bars()
        bars.append(_make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0845, 1.0830, 1.0840))
        bars.append(_make_bar("2024-01-15 08:15+00:00", 1.0840, 1.0870, 1.0839, 1.0860))
        bars.append(entry_bar)   # Retest bar → entry
        bars.append(exit_bar)    # Scenario bar
        return pd.DataFrame(bars)

    def test_long_gap_down_fills_at_open_not_stop(self):
        """Long trade: bar gaps DOWN through stop → fill at open (worse than stop)."""
        config = _base_config()
        engine = BacktestEngine(config=config)
        strat = BreakoutRetestStrategy(config=config)
        # Retest: entry = 1.0855, stop = low(1.0850) - 1pip = 1.0849
        retest = _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0862, 1.0850, 1.0855)
        # Exit bar: opens at 1.0830 (10 pips below stop of 1.0849) — gap down
        exit_bar = _make_bar("2024-01-15 08:45+00:00", 1.0830, 1.0832, 1.0828, 1.0831)
        df = self._make_simple_trade_df(retest, exit_bar)
        trades_df, _ = engine.run(df, strat, symbol="EURUSD")
        assert len(trades_df) == 1
        t = trades_df.iloc[0]
        assert "stop_loss" in t["exit_reason"]
        # Fill price must be at the open (1.0830), not the nominal stop (1.0849)
        assert t["exit"] == pytest.approx(1.0830, rel=1e-5)
        # Loss should be LARGER than 1R (gap slippage)
        assert t["gross_r"] < -1.0

    def test_long_normal_stop_no_gap(self):
        """Long trade: stop touched with no gap → fills at nominal stop."""
        config = _base_config()
        engine = BacktestEngine(config=config)
        strat = BreakoutRetestStrategy(config=config)
        retest = _make_bar("2024-01-15 08:30+00:00", 1.0860, 1.0862, 1.0850, 1.0855)
        # Open near entry, low dips exactly to stop
        exit_bar = _make_bar("2024-01-15 08:45+00:00", 1.0855, 1.0857, 1.0848, 1.0850)
        df = self._make_simple_trade_df(retest, exit_bar)
        trades_df, _ = engine.run(df, strat, symbol="EURUSD")
        assert len(trades_df) == 1
        t = trades_df.iloc[0]
        assert "stop_loss" in t["exit_reason"]
        # Fill should be at nominal stop (no gap)
        assert t["exit"] == pytest.approx(1.0849, abs=0.00011)

    def test_short_gap_above_stop_fills_at_open(self):
        """Short trade: bar gaps UP through stop → fill at open (worse than stop)."""
        from app.strategies.base import AsianRange as AR
        config = _base_config()
        engine = BacktestEngine(config=config)
        strat = BreakoutRetestStrategy(config=config)
        # We need a short setup: Asian range and short breakout
        bars = []
        for h in range(7):
            for m in (0, 15, 30, 45):
                bars.append(_make_bar(f"2024-01-15 {h:02d}:{m:02d}+00:00", 1.0835, 1.0850, 1.0820, 1.0835))
        bars.append(_make_bar("2024-01-15 08:00+00:00", 1.0835, 1.0840, 1.0825, 1.0830))
        # Short breakout: close < 1.08195 (Asian low 1.08200 - 0.5pip buffer)
        bars.append(_make_bar("2024-01-15 08:15+00:00", 1.0830, 1.0832, 1.0790, 1.0800))
        # Retest: high reaches 1.08195, close back below Asian low
        bars.append(_make_bar("2024-01-15 08:30+00:00", 1.0800, 1.0820, 1.0795, 1.0805))
        # Gap UP through stop: open = 1.0870 (above stop which is ~ high(1.0820) + 1pip = 1.0821)
        bars.append(_make_bar("2024-01-15 08:45+00:00", 1.0870, 1.0875, 1.0865, 1.0868))
        df = pd.DataFrame(bars)
        trades_df, _ = engine.run(df, strat, symbol="EURUSD")
        assert len(trades_df) == 1
        t = trades_df.iloc[0]
        assert t["direction"] == "short"
        assert "stop_loss" in t["exit_reason"]
        # Fill at open (1.0870), not nominal stop (~1.0821)
        assert t["exit"] == pytest.approx(1.0870, rel=1e-5)
        assert t["gross_r"] < -1.0
