"""CSV-Backed Trading Journal Manager.

Provides systematic tracking of forward-tested or live-executed trades:
- Rule compliance auditing
- Risk and R-multiple tracking
- Multi-timeframe screenshot links
- High-impact news proximity flags
- CSV import and export capabilities
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger("journal_manager")


@dataclass
class JournalEntry:
    """Individual trade journal record."""
    date: str
    currency_pair: str
    setup_type: str  # LB-BO-01, LB-SWEEP-01
    direction: str  # LONG, SHORT
    entry_price: float
    stop_loss: float
    take_profit: float
    position_size_lots: float
    risk_percentage: float
    outcome: str = "OPEN"  # WIN, LOSS, BREAKEVEN, OPEN
    r_multiple: Optional[float] = None
    dollar_pnl: Optional[float] = None
    screenshot_before: Optional[str] = None
    screenshot_after: Optional[str] = None
    news_conditions: Optional[str] = None
    rule_compliance: bool = True
    trading_notes: Optional[str] = None
    exit_price: Optional[float] = None
    exit_time: Optional[str] = None
    exit_reason: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class JournalManager:
    """Manages the trade journal storage and operations."""

    DEFAULT_COLUMNS = [
        "date", "currency_pair", "setup_type", "direction",
        "entry_price", "stop_loss", "take_profit", "position_size_lots",
        "risk_percentage", "outcome", "r_multiple", "dollar_pnl",
        "screenshot_before", "screenshot_after", "news_conditions",
        "rule_compliance", "trading_notes", "exit_price", "exit_time",
        "exit_reason", "created_at"
    ]

    def __init__(self, journal_csv_path: Path | str = "data/journal/trade_journal.csv") -> None:
        self.csv_path = Path(journal_csv_path)
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        """Initializes journal CSV file if not present."""
        if not self.csv_path.exists():
            df = pd.DataFrame(columns=self.DEFAULT_COLUMNS)
            df.to_csv(self.csv_path, index=False)

    def load_entries(self) -> pd.DataFrame:
        """Loads all journal entries into a pandas DataFrame."""
        if not self.csv_path.exists():
            return pd.DataFrame(columns=self.DEFAULT_COLUMNS)
        df = pd.read_csv(self.csv_path)
        return df

    def add_entry(self, entry: JournalEntry) -> None:
        """Appends a new journal entry."""
        df = self.load_entries()
        new_row = pd.DataFrame([asdict(entry)])
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(self.csv_path, index=False)
        logger.info(f"Logged new trade entry for {entry.currency_pair} on {entry.date}")

    def update_entry(
        self,
        index: int,
        outcome: str,
        exit_price: float,
        exit_time: str,
        exit_reason: str,
        r_multiple: float,
        dollar_pnl: float,
        notes: Optional[str] = None,
    ) -> None:
        """Updates an open trade with final outcome metrics."""
        df = self.load_entries()
        if 0 <= index < len(df):
            df.at[index, "outcome"] = outcome.upper()
            df.at[index, "exit_price"] = exit_price
            df.at[index, "exit_time"] = exit_time
            df.at[index, "exit_reason"] = exit_reason
            df.at[index, "r_multiple"] = r_multiple
            df.at[index, "dollar_pnl"] = dollar_pnl
            if notes:
                existing_notes = str(df.at[index, "trading_notes"] or "")
                df.at[index, "trading_notes"] = f"{existing_notes} | {notes}".strip(" |")
            df.to_csv(self.csv_path, index=False)
            logger.info(f"Updated trade at index {index}: Outcome={outcome}, R={r_multiple}")
        else:
            raise IndexError(f"Journal index out of range: {index}")

    def get_summary(self) -> Dict[str, Any]:
        """Calculates journal performance summary."""
        df = self.load_entries()
        if df.empty:
            return {"total_trades": 0, "win_rate": 0.0, "total_r": 0.0}

        closed = df[df["outcome"].isin(["WIN", "LOSS", "BREAKEVEN"])]
        if closed.empty:
            return {"total_logged": len(df), "open_trades": len(df), "closed_trades": 0}

        wins = closed[closed["outcome"] == "WIN"]
        losses = closed[closed["outcome"] == "LOSS"]
        total_r = float(closed["r_multiple"].fillna(0).sum())
        total_dollar = float(closed["dollar_pnl"].fillna(0).sum())

        return {
            "total_logged": len(df),
            "closed_trades": len(closed),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate_pct": round(len(wins) / len(closed) * 100.0, 2),
            "total_r": round(total_r, 2),
            "total_dollar_pnl": round(total_dollar, 2),
            "compliant_trades_pct": round(df["rule_compliance"].astype(bool).mean() * 100.0, 1),
        }
