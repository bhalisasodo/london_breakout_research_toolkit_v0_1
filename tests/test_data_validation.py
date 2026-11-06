"""Unit tests for DataValidator and DataCleaner."""

from datetime import datetime, timedelta, timezone
import pandas as pd
import pytest

from app.data.validator import DataValidator
from app.data.cleaner import DataCleaner, generate_synthetic_forex_data


def test_validator_detects_duplicates_and_invalid_ohlc():
    """Verifies that invalid OHLC logic and duplicate timestamps are correctly flagged."""
    validator = DataValidator(expected_interval_minutes=15)

    base_time = datetime(2024, 1, 15, 8, 0, tzinfo=timezone.utc)
    bad_data = pd.DataFrame([
        # Row 0: Valid
        {"timestamp": base_time, "open": 1.0850, "high": 1.0860, "low": 1.0845, "close": 1.0855},
        # Row 1: Duplicate timestamp
        {"timestamp": base_time, "open": 1.0850, "high": 1.0860, "low": 1.0845, "close": 1.0855},
        # Row 2: High < Low (Geometry error)
        {"timestamp": base_time + timedelta(minutes=15), "open": 1.0850, "high": 1.0830, "low": 1.0860, "close": 1.0840},
        # Row 3: Close > High
        {"timestamp": base_time + timedelta(minutes=30), "open": 1.0850, "high": 1.0860, "low": 1.0840, "close": 1.0870},
    ])

    report = validator.validate(bad_data, symbol="TEST")
    assert report.is_valid is False
    assert report.duplicates_count == 2
    assert report.invalid_ohlc_count == 2


def test_cleaner_removes_duplicates_and_sanitizes():
    """Verifies cleaner purges invalid rows and deduplicates."""
    cleaner = DataCleaner()
    base_time = datetime(2024, 1, 15, 8, 0, tzinfo=timezone.utc)

    dirty_df = pd.DataFrame([
        {"timestamp": base_time, "open": 1.0850, "high": 1.0860, "low": 1.0845, "close": 1.0855},
        {"timestamp": base_time, "open": 1.0850, "high": 1.0860, "low": 1.0845, "close": 1.0855},  # duplicate
        {"timestamp": base_time + timedelta(minutes=15), "open": 1.0855, "high": 1.0850, "low": 1.0860, "close": 1.0852},  # bad OHLC
        {"timestamp": base_time + timedelta(minutes=30), "open": 1.0855, "high": 1.0870, "low": 1.0850, "close": 1.0865},
    ])

    clean_df, report = cleaner.clean_dataframe(dirty_df, symbol="EURUSD")
    assert len(clean_df) == 2
    assert clean_df.duplicated("timestamp").sum() == 0
    assert report.is_valid is True
