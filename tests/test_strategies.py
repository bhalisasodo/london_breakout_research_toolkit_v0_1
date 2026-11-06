"""Unit tests for LB-BO-01 and LB-SWEEP-01 strategy logic."""

from datetime import datetime, timezone
import pandas as pd
import pytz
import pytest

from app.strategies.base import AsianRange
from app.strategies.breakout_retest import BreakoutRetestStrategy
from app.strategies.liquidity_sweep import LiquiditySweepStrategy


def test_lb_bo_01_breakout_and_retest():
    """Verifies that LB-BO-01 triggers on breakout candle followed by separate retest candle."""
    config = {
        "timezone": "Europe/London",
        "sessions": {"asian_start": "00:00", "asian_end": "07:00", "entry_start": "08:00", "entry_end": "10:00"},
        "strategy": {
            "pip_size": 0.0001,
            "breakout_buffer_pips": 0.5,
            "retest_tolerance_pips": 2.0,
            "stop_buffer_pips": 1.0,
            "min_body_fraction": 0.55,
            "reward_risk": 2.0,
        }
    }
    strat = BreakoutRetestStrategy(config=config)

    ar = AsianRange(
        date=datetime(2024, 1, 15).date(),
        high=1.08500,
        low=1.08200,
        range_pips=30.0,
        midpoint=1.08350,
        bar_count=28,
        is_valid=True,
    )

    tz = pytz.timezone("Europe/London")
    # Day bars:
    # 08:00 (minute 480) - consolidation inside
    # 08:15 (minute 495) - valid breakout above 1.08505 with strong body
    # 08:30 (minute 510) - retest candle: low dips to 1.08505 (touches Asian high), closes 1.08530
    bars = [
        {"timestamp": datetime(2024, 1, 15, 8, 0, tzinfo=tz), "minute": 480, "open": 1.08400, "high": 1.08450, "low": 1.08380, "close": 1.08420},
        {"timestamp": datetime(2024, 1, 15, 8, 15, tzinfo=tz), "minute": 495, "open": 1.08420, "high": 1.08580, "low": 1.08410, "close": 1.08560},
        {"timestamp": datetime(2024, 1, 15, 8, 30, tzinfo=tz), "minute": 510, "open": 1.08560, "high": 1.08570, "low": 1.08495, "close": 1.08530},
    ]
    df = pd.DataFrame(bars)

    signals = strat.evaluate_day(df, ar, symbol="EURUSD")
    assert len(signals) == 1
    sig = signals[0]
    assert sig.direction == 1
    assert sig.entry_price == 1.08530
    # Stop is low of retest bar (1.08495) minus stop buffer (1.0 pip = 0.00010) = 1.08485
    assert sig.stop_loss == pytest.approx(1.08485, rel=1e-5)
    # Risk price = 1.08530 - 1.08485 = 0.00045 (4.5 pips)
    # Target = 1.08530 + 2 * 0.00045 = 1.08620
    assert sig.take_profit == pytest.approx(1.08620, rel=1e-5)


def test_lb_sweep_01_liquidity_reversal():
    """Verifies that LB-SWEEP-01 triggers when high pierces Asian high but candle closes back inside."""
    config = {
        "timezone": "Europe/London",
        "sessions": {"asian_start": "00:00", "asian_end": "07:00", "entry_start": "08:00", "entry_end": "10:00"},
        "strategy": {
            "pip_size": 0.0001,
            "breakout_buffer_pips": 0.5,
            "stop_buffer_pips": 1.0,
            "reward_risk": 2.0,
        }
    }
    strat = LiquiditySweepStrategy(config=config)

    ar = AsianRange(
        date=datetime(2024, 1, 15).date(),
        high=1.08500,
        low=1.08200,
        range_pips=30.0,
        midpoint=1.08350,
        bar_count=28,
        is_valid=True,
    )

    tz = pytz.timezone("Europe/London")
    # At 08:15, price spikes up to 1.08530 (above 1.08505), but closes down at 1.08470 (inside Asian range)
    bars = [
        {"timestamp": datetime(2024, 1, 15, 8, 15, tzinfo=tz), "minute": 495, "open": 1.08480, "high": 1.08530, "low": 1.08460, "close": 1.08470},
    ]
    df = pd.DataFrame(bars)

    signals = strat.evaluate_day(df, ar, symbol="EURUSD")
    assert len(signals) == 1
    sig = signals[0]
    assert sig.direction == -1  # Short reversal
    assert sig.entry_price == 1.08470
    # Stop is spike high (1.08530) + 1 pip (0.00010) = 1.08540
    assert sig.stop_loss == pytest.approx(1.08540, rel=1e-5)
