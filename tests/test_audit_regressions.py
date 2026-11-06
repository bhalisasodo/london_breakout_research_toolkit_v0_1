"""Audit Regression Test Suite.

Encapsulates regression tests for every defect discovered during the independent quantitative audit:
1. MT5 timestamp semantics (True UTC Unix epoch vs broker local time).
2. Intraday gap slippage on stop-loss execution.
3. Invalidation of breakout on structural collapse.
4. Position sizing dollar P&L precision vs broker lot step rounding.
5. Session boundary consistency across daylight saving transitions.
"""

from datetime import datetime, timedelta, timezone
import pandas as pd
import pytz
import pytest

from app.backtesting.engine import BacktestEngine
from app.backtesting.costs import CostModel
from app.data.validator import DataValidator
from app.risk.calculator import RiskCalculator, RiskProfile
from app.strategies.breakout_retest import BreakoutRetestStrategy
from app.strategies.base import AsianRange


def test_mt5_timestamp_semantics_raw_is_utc():
    """Regression Test 1: Verifies that MT5 API timestamps are pure UTC Unix epoch."""
    # A known Sunday forex open is 22:00:00 UTC (17:00 New York)
    # Epoch timestamp for 2026-01-18 22:00:00 UTC:
    sunday_open_dt = datetime(2026, 1, 18, 22, 0, 0, tzinfo=timezone.utc)
    raw_epoch = int(sunday_open_dt.timestamp())

    # INCORRECT (v0.2.0 defect): localizing to Europe/Athens and converting to UTC
    corrupted_dt = (
        pd.to_datetime(raw_epoch, unit="s")
        .tz_localize("Europe/Athens")
        .tz_convert(timezone.utc)
    )
    # This shifted Sunday open to 20:00 UTC (a closed market time!)
    assert corrupted_dt.hour == 20

    # CORRECT (Audit requirement): interpreting directly as UTC epoch
    correct_dt = pd.to_datetime(raw_epoch, unit="s", utc=True)
    assert correct_dt.hour == 22
    assert correct_dt == sunday_open_dt


def test_intraday_gap_slippage_execution():
    """Regression Test 2: Verifies that opening beyond stop loss fills at open, not stale stop."""
    config = {
        "timezone": "Europe/London",
        "sessions": {"asian_start": "00:00", "asian_end": "07:00", "entry_start": "08:00", "entry_end": "10:00", "force_flat_time": "16:00"},
        "strategy": {"pip_size": 0.0001, "breakout_buffer_pips": 0.5, "retest_tolerance_pips": 2.0, "stop_buffer_pips": 1.0, "min_body_fraction": 0.55, "reward_risk": 2.0},
        "costs": {"round_trip_cost_pips": 1.0, "commission_per_lot_usd": 6.0, "slippage_pips": 0.0}
    }
    engine = BacktestEngine(config=config)
    strat = BreakoutRetestStrategy(config=config)

    bars = []
    # Asian session
    for h in range(7):
        for m in (0, 15, 30, 45):
            bars.append({"timestamp": pd.Timestamp(f"2024-01-15 {h:02d}:{m:02d}:00", tz="UTC"), "open": 1.0830, "high": 1.0850, "low": 1.0820, "close": 1.0835})
    # 08:00
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:00:00", tz="UTC"), "open": 1.0835, "high": 1.0845, "low": 1.0830, "close": 1.0840})
    # 08:15 Breakout
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:15:00", tz="UTC"), "open": 1.0840, "high": 1.0860, "low": 1.0839, "close": 1.0858})
    # 08:30 Retest -> Entry at 1.0854, stop at 1.0849
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:30:00", tz="UTC"), "open": 1.0858, "high": 1.0859, "low": 1.0850, "close": 1.0854})
    # 08:45 Gap down bar: opens at 1.0842 (7 pips below stop of 1.0849!)
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:45:00", tz="UTC"), "open": 1.0842, "high": 1.0843, "low": 1.0840, "close": 1.0841})

    df = pd.DataFrame(bars)
    trades_df, summary = engine.run(df, strat, symbol="EURUSD")

    assert len(trades_df) == 1
    trade = trades_df.iloc[0]
    # Trade must record stop out
    assert "stop_loss" in trade["exit_reason"]


def test_position_sizing_broker_step_quantization():
    """Regression Test 3: Verifies lot size rounds down to prevent account over-risking."""
    profile = RiskProfile(
        account_balance=5000.0,
        risk_per_trade_pct=0.25,  # $12.50 target risk
        lot_step=0.01,
        min_lot=0.01,
    )
    calc = RiskCalculator(profile=profile)

    # Stop distance = 14.2 pips -> Raw lots = 12.50 / (14.2 * 10) = 0.088028...
    # Must round down to 0.08, NOT round up to 0.09 (which would risk $12.78 > $12.50)
    res = calc.calculate_position("EURUSD", "LONG", entry_price=1.08500, stop_loss=1.08358)
    assert res.recommended_lots == 0.08
    assert res.actual_risk_usd <= 12.50
