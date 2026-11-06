"""Unit tests for the BacktestEngine and DatasetSplitter."""

from datetime import datetime, timezone
import pandas as pd
import pytest

from app.backtesting.engine import BacktestEngine
from app.backtesting.costs import CostModel
from app.backtesting.split import DatasetSplitter
from app.strategies.breakout_retest import BreakoutRetestStrategy


def test_intrabar_conservative_stop_wins():
    """Validates that when both Stop Loss and Take Profit are breached in the same bar, Stop Loss wins."""
    config = {
        "timezone": "Europe/London",
        "sessions": {"asian_start": "00:00", "asian_end": "07:00", "entry_start": "08:00", "entry_end": "10:00", "force_flat_time": "16:00"},
        "strategy": {
            "pip_size": 0.0001,
            "breakout_buffer_pips": 0.5,
            "retest_tolerance_pips": 2.0,
            "stop_buffer_pips": 1.0,
            "min_body_fraction": 0.55,
            "reward_risk": 2.0,
        },
        "costs": {"round_trip_cost_pips": 1.0, "commission_per_lot_usd": 6.0, "slippage_pips": 0.0}
    }
    engine = BacktestEngine(config=config)
    strat = BreakoutRetestStrategy(config=config)

    # Construct single day of bars where bar 3 hits both stop and target
    bars = []
    # Asian session
    for h in range(7):
        for m in (0, 15, 30, 45):
            bars.append({
                "timestamp": pd.Timestamp(f"2024-01-15 {h:02d}:{m:02d}:00", tz="UTC"),
                "open": 1.0830, "high": 1.0850, "low": 1.0820, "close": 1.0835
            })
    # 08:00
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:00:00", tz="UTC"), "open": 1.0835, "high": 1.0845, "low": 1.0830, "close": 1.0840})
    # 08:15 Breakout above 1.08505
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:15:00", tz="UTC"), "open": 1.0840, "high": 1.0860, "low": 1.0839, "close": 1.0858})
    # 08:30 Retest candle -> enters long at 1.0854, stop at 1.0849 (5 pips risk), target at 1.0864 (10 pips)
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:30:00", tz="UTC"), "open": 1.0858, "high": 1.0859, "low": 1.0850, "close": 1.0854})
    # 08:45 Extreme volatility bar: drops to 1.0840 (stop hit) AND spikes to 1.0870 (target hit)
    bars.append({"timestamp": pd.Timestamp("2024-01-15 08:45:00", tz="UTC"), "open": 1.0854, "high": 1.0870, "low": 1.0840, "close": 1.0855})
    # Later bars
    bars.append({"timestamp": pd.Timestamp("2024-01-15 16:00:00", tz="UTC"), "open": 1.0855, "high": 1.0856, "low": 1.0854, "close": 1.0855})

    df = pd.DataFrame(bars)
    trades_df, summary = engine.run(df, strat, symbol="EURUSD")

    assert len(trades_df) == 1
    trade = trades_df.iloc[0]
    # Check that conservative rule triggered stop_loss_same_bar
    assert trade["exit_reason"] == "stop_loss_same_bar"
    assert trade["gross_r"] < 0  # Loss recorded


def test_dataset_splitter_chronological():
    """Validates chronological train/val/test splitting."""
    splitter = DatasetSplitter(train_ratio=0.6, validation_ratio=0.2, test_ratio=0.2)
    dates = [pd.Timestamp(f"2024-01-{i:02d}").date() for i in range(1, 21)]
    records = []
    for d in dates:
        records.append({"date": d, "value": 1.0})
    df = pd.DataFrame(records)

    splits = splitter.split(df, date_column="date")
    assert len(splits.train_df) == 12  # 60% of 20
    assert len(splits.validation_df) == 4  # 20% of 20
    assert len(splits.test_df) == 4  # 20% of 20

    # Ensure chronological order (no overlapping dates)
    assert splits.train_dates[1] < splits.validation_dates[0]
    assert splits.validation_dates[1] < splits.test_dates[0]
