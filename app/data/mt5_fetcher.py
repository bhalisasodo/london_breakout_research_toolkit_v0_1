"""Exness MT5 Historical Data Acquisition Module.

Connects to an already installed and running MetaTrader 5 terminal,
auto-discovers symbol suffixes, extracts M15/M5 OHLC data, converts broker
timestamps to UTC, and stores raw data with provenance metadata.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import pytz

# Setup logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("mt5_fetcher")

# Timeframe mapping
TIMEFRAME_MAP = {
    "M1": 1,
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "H1": 60 * 1,
    "H4": 60 * 4,
    "D1": 60 * 24,
}


class MT5DataFetcher:
    """Acquires historical OHLC data from MetaTrader 5 with provenance tracking."""

    def __init__(
        self,
        terminal_path: Optional[str] = None,
        server_timezone: str = "Europe/Athens",  # Exness server typically GMT+2 / GMT+3 DST (EET/EEST)
        raw_dir: Path | str = "data/raw",
        meta_dir: Path | str = "data/metadata",
    ) -> None:
        self.terminal_path = terminal_path
        self.server_timezone = pytz.timezone(server_timezone)
        self.raw_dir = Path(raw_dir)
        self.meta_dir = Path(meta_dir)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.meta_dir.mkdir(parents=True, exist_ok=True)
        self._mt5: Any = None
        self._connected = False

    def connect(self) -> bool:
        """Connects to the MT5 terminal without passing or storing credentials."""
        try:
            import MetaTrader5 as mt5
            self._mt5 = mt5
        except ImportError:
            logger.error("MetaTrader5 package is not installed. Please run: pip install MetaTrader5")
            return False

        init_kwargs: Dict[str, Any] = {}
        if self.terminal_path:
            init_kwargs["path"] = self.terminal_path

        if not self._mt5.initialize(**init_kwargs):
            err = self._mt5.last_error()
            logger.error(f"Failed to initialize MetaTrader 5: {err}")
            return False

        term_info = self._mt5.terminal_info()
        acc_info = self._mt5.account_info()
        logger.info(
            f"Connected to MT5 terminal: {getattr(term_info, 'name', 'Unknown')}, "
            f"Build: {getattr(term_info, 'build', 'Unknown')}, "
            f"Account: {getattr(acc_info, 'login', 'Unknown')} ({getattr(acc_info, 'server', 'Unknown')})"
        )
        self._connected = True
        return True

    def disconnect(self) -> None:
        """Disconnects cleanly from the MT5 API."""
        if self._mt5 and self._connected:
            self._mt5.shutdown()
            self._connected = False
            logger.info("MT5 connection shut down cleanly.")

    def find_symbol(self, base_symbol: str) -> Optional[str]:
        """Auto-discovers the broker's specific symbol name including suffix.

        E.g. matches 'EURUSD' to 'EURUSDm', 'EURUSD.a', 'EURUSDc', etc.
        """
        if not self._connected:
            raise RuntimeError("MT5 not connected. Call connect() first.")

        base_clean = base_symbol.upper().replace("/", "")
        all_symbols = self._mt5.symbols_get()
        if not all_symbols:
            logger.warning("No symbols retrieved from MT5.")
            return None

        candidates = []
        for s in all_symbols:
            name = s.name
            if name.upper().startswith(base_clean):
                candidates.append(name)

        if not candidates:
            logger.warning(f"No match found for base symbol {base_clean}.")
            return None

        # Prioritize exact match, then standard suffix 'm' (Exness Standard), then shortest
        if base_clean in candidates:
            selected = base_clean
        elif f"{base_clean}m" in candidates:
            selected = f"{base_clean}m"
        else:
            candidates.sort(key=len)
            selected = candidates[0]

        logger.info(f"Discovered matching symbol for {base_symbol}: '{selected}' (candidates: {candidates})")
        return selected

    def fetch_historical_bars(
        self,
        symbol: str,
        timeframe_str: str = "M15",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        count: Optional[int] = None,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Retrieves historical bars from MT5, converting server timestamps to UTC."""
        if not self._connected:
            raise RuntimeError("MT5 not connected.")

        resolved_symbol = self.find_symbol(symbol)
        if not resolved_symbol:
            raise ValueError(f"Could not resolve symbol for {symbol}")

        # Ensure symbol is selected in Market Watch
        if not self._mt5.symbol_select(resolved_symbol, True):
            logger.warning(f"Could not select symbol {resolved_symbol} in Market Watch.")

        sym_info = self._mt5.symbol_info(resolved_symbol)
        tf_code = getattr(self._mt5, f"TIMEFRAME_{timeframe_str.upper()}", None)
        if tf_code is None:
            raise ValueError(f"Unsupported timeframe: {timeframe_str}")

        rates = None
        target_count = count if count is not None else (50000 if timeframe_str == "M15" else 150000)
        
        if start_date is not None and end_date is not None:
            # Naive datetimes for copy_rates_range
            logger.info(f"Fetching {resolved_symbol} {timeframe_str} from {start_date} to {end_date}...")
            rates = self._mt5.copy_rates_range(resolved_symbol, tf_code, start_date, end_date)
            df = pd.DataFrame(rates) if rates is not None and len(rates) > 0 else pd.DataFrame()
        else:
            logger.info(f"Fetching up to {target_count} bars for {resolved_symbol} {timeframe_str} using chunked pagination...")
            all_chunks = []
            chunk_size = 50000
            current_pos = 0
            
            while current_pos < target_count:
                fetch_len = min(chunk_size, target_count - current_pos)
                chunk_rates = self._mt5.copy_rates_from_pos(resolved_symbol, tf_code, current_pos, fetch_len)
                if chunk_rates is None or len(chunk_rates) == 0:
                    logger.info(f"Reached available broker history limit at pos={current_pos}.")
                    break
                all_chunks.append(pd.DataFrame(chunk_rates))
                current_pos += len(chunk_rates)
                if len(chunk_rates) < fetch_len:
                    logger.info(f"Broker returned partial chunk ({len(chunk_rates)} < {fetch_len}). End of history reached.")
                    break

            if all_chunks:
                df = pd.concat(all_chunks).drop_duplicates("time").sort_values("time").reset_index(drop=True)
            else:
                df = pd.DataFrame()

        if df.empty:
            err = self._mt5.last_error()
            raise RuntimeError(f"No rates returned for {resolved_symbol} {timeframe_str}: {err}")

        # In MetaTrader 5 Python API, 'time' is returned as standard Unix epoch seconds (UTC).
        # Do not localize to broker local timezone, as that introduces negative time shift.
        utc_dt = pd.to_datetime(df["time"], unit="s", utc=True)

        df["timestamp"] = utc_dt
        df = df[["timestamp", "open", "high", "low", "close", "tick_volume", "spread"]].copy()
        df = df.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)

        meta: Dict[str, Any] = {
            "requested_symbol": symbol,
            "broker_symbol": resolved_symbol,
            "timeframe": timeframe_str,
            "server_timezone": str(self.server_timezone),
            "start_time_utc": df["timestamp"].iloc[0].isoformat() if not df.empty else None,
            "end_time_utc": df["timestamp"].iloc[-1].isoformat() if not df.empty else None,
            "bar_count": len(df),
            "export_time_utc": datetime.now(timezone.utc).isoformat(),
            "symbol_digits": getattr(sym_info, "digits", 5),
            "symbol_point": getattr(sym_info, "point", 0.00001),
            "pip_size": 10 ** (-(getattr(sym_info, "digits", 5) - 1)) if getattr(sym_info, "digits", 5) in (3, 5) else 0.0001,
        }

        return df, meta

    def save_data(
        self,
        df: pd.DataFrame,
        meta: Dict[str, Any],
        prefix: str = "",
    ) -> Tuple[Path, Path]:
        """Saves raw CSV and metadata JSON."""
        symbol = meta["requested_symbol"].upper().replace("/", "")
        tf = meta["timeframe"].upper()
        prefix_str = f"{prefix}_" if prefix else ""
        csv_path = self.raw_dir / f"{prefix_str}{symbol}_{tf}_raw.csv"
        meta_path = self.meta_dir / f"{prefix_str}{symbol}_{tf}_metadata.json"

        # Export timestamps in ISO-8601 format
        df_export = df.copy()
        df_export["timestamp"] = df_export["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        df_export.to_csv(csv_path, index=False)
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

        logger.info(f"Saved raw data to {csv_path} ({len(df)} rows)")
        logger.info(f"Saved metadata to {meta_path}")
        return csv_path, meta_path


def main():
    parser = argparse.ArgumentParser(description="Fetch historical data from Exness MT5")
    parser.add_argument("--symbols", nargs="+", default=["EURUSD", "GBPUSD"], help="Forex symbols to fetch")
    parser.add_argument("--timeframe", default="M15", choices=["M5", "M15", "H1", "D1"], help="Candle timeframe")
    parser.add_argument("--bars", type=int, default=50000, help="Number of bars to fetch")
    parser.add_argument("--start", type=str, default=None, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default=None, help="End date (YYYY-MM-DD)")
    parser.add_argument("--terminal-path", type=str, default=None, help="Path to terminal64.exe if custom")
    parser.add_argument("--server-tz", default="Europe/Athens", help="Broker server timezone")
    args = parser.parse_args()

    fetcher = MT5DataFetcher(terminal_path=args.terminal_path, server_timezone=args.server_tz)
    if not fetcher.connect():
        logger.error("Could not connect to MT5. Ensure MT5 is running and logged in.")
        return

    try:
        start_dt = datetime.strptime(args.start, "%Y-%m-%d") if args.start else None
        end_dt = datetime.strptime(args.end, "%Y-%m-%d") if args.end else None

        for sym in args.symbols:
            try:
                df, meta = fetcher.fetch_historical_bars(
                    symbol=sym,
                    timeframe_str=args.timeframe,
                    start_date=start_dt,
                    end_date=end_dt,
                    count=args.bars if not start_dt else None,
                )
                fetcher.save_data(df, meta)
            except Exception as e:
                logger.error(f"Failed to fetch {sym}: {e}", exc_info=True)
    finally:
        fetcher.disconnect()


if __name__ == "__main__":
    main()
