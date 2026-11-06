"""Unit tests for London session timing and daylight-saving transitions."""

from datetime import datetime, timezone
import pandas as pd
import pytz
import pytest

from app.strategies.breakout_retest import BreakoutRetestStrategy
from app.strategies.base import AsianRange


def test_london_timezone_dst_transitions():
    """Verifies that Europe/London accurately differentiates GMT (UTC+0) and BST (UTC+1)."""
    tz = pytz.timezone("Europe/London")

    # Winter (GMT): 2024-01-15 00:00 UTC is 00:00 London
    dt_winter = datetime(2024, 1, 15, 0, 0, tzinfo=timezone.utc)
    local_winter = dt_winter.astimezone(tz)
    assert local_winter.hour == 0
    assert local_winter.strftime("%Z") == "GMT"

    # Summer (BST): 2024-07-15 00:00 UTC is 01:00 London
    dt_summer = datetime(2024, 7, 15, 0, 0, tzinfo=timezone.utc)
    local_summer = dt_summer.astimezone(tz)
    assert local_summer.hour == 1
    assert local_summer.strftime("%Z") == "BST"


def test_asian_range_calculation():
    """Verifies Asian range calculation during 00:00 - 07:00 London local time."""
    config = {
        "timezone": "Europe/London",
        "sessions": {"asian_start": "00:00", "asian_end": "07:00"},
        "strategy": {"pip_size": 0.0001, "min_asian_range_pips": 10.0, "max_asian_range_pips": 60.0},
    }
    strategy = BreakoutRetestStrategy(config=config)

    # Create M15 bars covering full London day (2024-01-15)
    tz = pytz.timezone("Europe/London")
    dates = pd.date_range("2024-01-15 00:00", "2024-01-15 23:45", freq="15min", tz=tz)
    bars = []
    for dt in dates:
        minute = dt.hour * 60 + dt.minute
        # Between 00:00 and 07:00, high = 1.0850, low = 1.0820
        high = 1.0850 if minute < 420 else 1.0890
        low = 1.0820 if minute < 420 else 1.0810
        bars.append({
            "timestamp": dt.astimezone(timezone.utc),
            "local": dt,
            "minute": minute,
            "open": 1.0830,
            "high": high,
            "low": low,
            "close": 1.0835,
        })

    day_df = pd.DataFrame(bars)
    ar = strategy.calculate_asian_range(day_df)

    assert ar is not None
    assert ar.high == 1.0850
    assert ar.low == 1.0820
    assert ar.range_pips == pytest.approx(30.0, rel=1e-3)
    assert ar.midpoint == pytest.approx(1.0835, rel=1e-5)
    assert ar.is_valid is True
