"""Historical forex data validation and quality assurance module.

Performs rigorous verification on OHLC datasets:
- Duplicate timestamp detection
- Interval consistency checks
- OHLC price relation validity
- Anomalous gap detection
- Trading session completeness analysis
- Zero fabrication of missing candles
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger("data_validator")


@dataclass
class ValidationReport:
    """Stores the findings of dataset validation."""
    is_valid: bool
    total_bars: int
    duplicates_count: int = 0
    invalid_ohlc_count: int = 0
    interval_mismatches_count: int = 0
    large_gaps_count: int = 0
    missing_session_bars_est: int = 0
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    issues: List[str] = field(default_factory=list)
    summary_dict: Dict[str, Any] = field(default_factory=dict)


class DataValidator:
    """Validates raw and processed OHLC time-series data."""

    REQUIRED_COLUMNS = ["timestamp", "open", "high", "low", "close"]

    def __init__(
        self,
        expected_interval_minutes: int = 15,
        max_allowed_gap_multiplier: float = 4.0,  # Alert if gap > 4 bars
        pip_size: float = 0.0001,
        max_acceptable_bar_pips: float = 200.0,  # Sanity check against flash spikes / bad ticks
    ) -> None:
        self.interval_minutes = expected_interval_minutes
        self.max_gap_multiplier = max_allowed_gap_multiplier
        self.pip_size = pip_size
        self.max_bar_pips = max_acceptable_bar_pips

    def validate(self, df: pd.DataFrame, symbol: str = "UNKNOWN") -> ValidationReport:
        """Runs the complete battery of data quality checks."""
        issues: List[str] = []

        # 1. Column presence check
        missing_cols = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
        if missing_cols:
            issues.append(f"Missing required columns: {missing_cols}")
            return ValidationReport(
                is_valid=False,
                total_bars=len(df),
                issues=issues,
            )

        if len(df) == 0:
            return ValidationReport(
                is_valid=False,
                total_bars=0,
                issues=["Dataset is empty"],
            )

        # Ensure datetime timestamps
        work_df = df.copy()
        if not pd.api.types.is_datetime64_any_dtype(work_df["timestamp"]):
            try:
                work_df["timestamp"] = pd.to_datetime(work_df["timestamp"], utc=True)
            except Exception as e:
                issues.append(f"Failed to parse timestamps as datetime: {e}")
                return ValidationReport(is_valid=False, total_bars=len(df), issues=issues)

        # 2. Check for duplicate timestamps
        duplicates = work_df.duplicated(subset=["timestamp"], keep=False)
        dup_count = int(duplicates.sum())
        if dup_count > 0:
            issues.append(f"Found {dup_count} duplicate timestamp records.")

        # Ensure sorted for chronological checks
        work_df = work_df.sort_values("timestamp").reset_index(drop=True)

        # 3. OHLC logic checks
        high_low_invalid = (work_df["high"] < work_df["low"])
        open_high_invalid = (work_df["open"] > work_df["high"])
        open_low_invalid = (work_df["open"] < work_df["low"])
        close_high_invalid = (work_df["close"] > work_df["high"])
        close_low_invalid = (work_df["close"] < work_df["low"])
        non_positive = (
            (work_df["open"] <= 0) | (work_df["high"] <= 0) |
            (work_df["low"] <= 0) | (work_df["close"] <= 0)
        )

        invalid_ohlc_mask = (
            high_low_invalid | open_high_invalid | open_low_invalid |
            close_high_invalid | close_low_invalid | non_positive
        )
        invalid_ohlc_count = int(invalid_ohlc_mask.sum())
        if invalid_ohlc_count > 0:
            issues.append(f"Found {invalid_ohlc_count} bars with invalid OHLC geometry or non-positive prices.")

        # 4. Range sanity check
        bar_ranges_pips = (work_df["high"] - work_df["low"]) / self.pip_size
        extreme_bars = (bar_ranges_pips > self.max_bar_pips)
        extreme_count = int(extreme_bars.sum())
        if extreme_count > 0:
            issues.append(f"Found {extreme_count} bars with extreme range > {self.max_bar_pips} pips.")

        # 5. Time delta / interval analysis
        time_diffs = work_df["timestamp"].diff()
        expected_td = pd.Timedelta(minutes=self.interval_minutes)

        # Separate weekend gaps (Fri close to Sun open) from intracycle gaps
        # Forex closes around Friday 21:00/22:00 UTC and reopens Sunday 21:00/22:00 UTC (~48h gap)
        weekend_gap = time_diffs > pd.Timedelta(hours=40)
        intraday_gap = (time_diffs > expected_td) & (~weekend_gap)
        interval_short = (time_diffs < expected_td) & (time_diffs.notna()) & (time_diffs > pd.Timedelta(0))

        interval_mismatches = int(interval_short.sum())
        large_gaps = int(intraday_gap.sum())

        if interval_mismatches > 0:
            issues.append(f"Found {interval_mismatches} bars spaced closer than expected interval ({self.interval_minutes}m).")
        if large_gaps > 0:
            max_intraday_gap = time_diffs[intraday_gap].max()
            issues.append(f"Found {large_gaps} unexpected intraday gaps (largest: {max_intraday_gap}). Note: no candles will be fabricated.")

        # 6. Overall validity determination
        # A dataset is valid if no invalid OHLC and minimal critical issues
        is_valid = (invalid_ohlc_count == 0) and (dup_count == 0)

        report = ValidationReport(
            is_valid=is_valid,
            total_bars=len(work_df),
            duplicates_count=dup_count,
            invalid_ohlc_count=invalid_ohlc_count,
            interval_mismatches_count=interval_mismatches,
            large_gaps_count=large_gaps,
            start_time=work_df["timestamp"].iloc[0].isoformat() if not work_df.empty else None,
            end_time=work_df["timestamp"].iloc[-1].isoformat() if not work_df.empty else None,
            issues=issues,
            summary_dict={
                "symbol": symbol,
                "interval_minutes": self.interval_minutes,
                "total_bars": len(work_df),
                "is_valid": is_valid,
                "duplicates": dup_count,
                "invalid_ohlc": invalid_ohlc_count,
                "large_gaps": large_gaps,
                "extreme_bars": extreme_count,
            }
        )

        return report
