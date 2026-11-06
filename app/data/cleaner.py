"""Historical Data Cleaning and Synthetic Generator Module.

Cleans raw OHLC CSV data and produces processed research-ready datasets.
Also provides a realistic synthetic OHLC data generator with London breakout
dynamics for unit tests and offline strategy validation.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd

from .validator import DataValidator, ValidationReport

logger = logging.getLogger("data_cleaner")


class DataCleaner:
    """Cleans and standardizes raw OHLC datasets for research."""

    def __init__(
        self,
        raw_dir: Path | str = "data/raw",
        processed_dir: Path | str = "data/processed",
        validator: Optional[DataValidator] = None,
    ) -> None:
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.validator = validator or DataValidator()

    def clean_file(
        self,
        raw_csv_path: Path | str,
        symbol: str,
        timeframe: str = "M15",
    ) -> Tuple[pd.DataFrame, ValidationReport]:
        """Loads a raw CSV, validates, cleans duplicates/malformed rows, and saves processed CSV."""
        path = Path(raw_csv_path)
        if not path.exists():
            raise FileNotFoundError(f"Raw data file not found: {path}")

        df = pd.read_csv(path)
        cleaned_df, report = self.clean_dataframe(df, symbol=symbol)

        out_path = self.processed_dir / f"{symbol.upper()}_{timeframe.upper()}.csv"
        # Export with standard ISO-8601 timestamps
        export_df = cleaned_df.copy()
        export_df["timestamp"] = export_df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        export_df.to_csv(out_path, index=False)
        logger.info(f"Cleaned data saved to {out_path} ({len(cleaned_df)} bars)")
        return cleaned_df, report

    def clean_dataframe(
        self,
        df: pd.DataFrame,
        symbol: str = "UNKNOWN",
    ) -> Tuple[pd.DataFrame, ValidationReport]:
        """Cleans in-memory dataframe."""
        df = df.copy()

        # Timestamp conversion to UTC
        if not pd.api.types.is_datetime64_any_dtype(df["timestamp"]):
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")

        # Drop rows with unparseable timestamps
        df = df.dropna(subset=["timestamp"])

        # Numeric conversions
        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        df = df.dropna(subset=["open", "high", "low", "close"])

        # Sort chronologically
        df = df.sort_values("timestamp")

        # Drop duplicate timestamps, keeping first
        df = df.drop_duplicates(subset=["timestamp"], keep="first")

        # Filter out logically impossible OHLC rows
        valid_ohlc = (
            (df["high"] >= df["low"]) &
            (df["high"] >= df["open"]) &
            (df["high"] >= df["close"]) &
            (df["low"] <= df["open"]) &
            (df["low"] <= df["close"]) &
            (df["open"] > 0)
        )
        df = df[valid_ohlc].reset_index(drop=True)

        report = self.validator.validate(df, symbol=symbol)
        return df, report


def generate_synthetic_forex_data(
    symbol: str = "EURUSD",
    start_date: str = "2024-01-01",
    days: int = 365,
    timeframe_minutes: int = 15,
    seed: int = 42,
    base_price: float = 1.0850,
) -> pd.DataFrame:
    """Generates synthetic intraday forex OHLC data with realistic Asian/London session behavior.

    Used strictly for unit testing, offline validation, and pipeline verification.
    NEVER use for claiming trading profitability!
    """
    np.random.seed(seed)
    start_dt = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
    bars_per_day = (24 * 60) // timeframe_minutes
    total_bars = days * bars_per_day

    timestamps = [start_dt + timedelta(minutes=i * timeframe_minutes) for i in range(total_bars)]
    
    # Filter out weekends (Saturday 00:00 UTC to Sunday 21:00 UTC)
    valid_records = []
    current_price = base_price
    pip = 0.0001 if "JPY" not in symbol else 0.01

    for ts in timestamps:
        weekday = ts.weekday()
        hour = ts.hour
        # Weekend filter
        if weekday == 5:  # Saturday
            continue
        if weekday == 6 and hour < 21:  # Sunday before open
            continue

        # London hour in UTC (winter/summer approx)
        # Asian session: 00:00 to 07:00 London
        # London session: 08:00 to 16:00 London
        is_asian = (0 <= hour < 7)
        is_london = (7 <= hour < 15)

        # Volatility regime
        if is_asian:
            vol = 0.0002  # Low volatility consolidation
            drift = np.random.normal(0, 0.00005)
        elif is_london:
            vol = 0.0008  # Higher breakout volatility
            drift = np.random.normal(0, 0.0002)
        else:
            vol = 0.0004
            drift = np.random.normal(0, 0.0001)

        open_p = current_price
        ret = np.random.normal(drift, vol)
        close_p = open_p + ret

        high_noise = abs(np.random.normal(0, vol * 0.8))
        low_noise = abs(np.random.normal(0, vol * 0.8))
        high_p = max(open_p, close_p) + high_noise
        low_p = min(open_p, close_p) - low_noise

        current_price = close_p
        valid_records.append({
            "timestamp": ts,
            "open": round(open_p, 5),
            "high": round(high_p, 5),
            "low": round(low_p, 5),
            "close": round(close_p, 5),
            "tick_volume": int(np.random.randint(50, 500)),
            "spread": int(np.random.randint(6, 14)),
        })

    df = pd.DataFrame(valid_records)
    return df
