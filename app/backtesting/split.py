"""Chronological Dataset Splitting for Walk-Forward Discipline.

Ensures strict separation between development, validation, and untouched
out-of-sample test datasets by trading date to prevent look-ahead bias and overfitting.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Tuple

import pandas as pd


@dataclass
class DatasetSplits:
    """Holds partitioned dataframes for each chronological phase."""
    train_df: pd.DataFrame
    validation_df: pd.DataFrame
    test_df: pd.DataFrame
    train_dates: Tuple[date, date]
    validation_dates: Tuple[date, date]
    test_dates: Tuple[date, date]


class DatasetSplitter:
    """Partitions time-series data chronologically by distinct trading dates."""

    def __init__(
        self,
        train_ratio: float = 0.60,
        validation_ratio: float = 0.20,
        test_ratio: float = 0.20,
    ) -> None:
        if abs((train_ratio + validation_ratio + test_ratio) - 1.0) > 1e-5:
            raise ValueError("Split ratios must sum to 1.0")
        self.train_ratio = train_ratio
        self.val_ratio = validation_ratio
        self.test_ratio = test_ratio

    def split(self, df: pd.DataFrame, date_column: str = "date") -> DatasetSplits:
        """Splits dataframe into chronological train, validation, and test datasets."""
        if date_column not in df.columns:
            raise ValueError(f"Column '{date_column}' not found in dataframe.")

        unique_dates = sorted(df[date_column].unique())
        total_days = len(unique_dates)

        if total_days < 10:
            raise ValueError(f"Insufficient unique dates for meaningful split: {total_days}")

        train_cutoff_idx = int(total_days * self.train_ratio)
        val_cutoff_idx = int(total_days * (self.train_ratio + self.val_ratio))

        train_dates_list = unique_dates[:train_cutoff_idx]
        val_dates_list = unique_dates[train_cutoff_idx:val_cutoff_idx]
        test_dates_list = unique_dates[val_cutoff_idx:]

        train_df = df[df[date_column].isin(train_dates_list)].reset_index(drop=True)
        val_df = df[df[date_column].isin(val_dates_list)].reset_index(drop=True)
        test_df = df[df[date_column].isin(test_dates_list)].reset_index(drop=True)

        return DatasetSplits(
            train_df=train_df,
            validation_df=val_df,
            test_df=test_df,
            train_dates=(train_dates_list[0], train_dates_list[-1]),
            validation_dates=(val_dates_list[0], val_dates_list[-1]),
            test_dates=(test_dates_list[0], test_dates_list[-1]),
        )
