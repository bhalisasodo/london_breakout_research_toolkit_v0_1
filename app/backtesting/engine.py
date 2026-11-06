"""Event-Driven Forex Backtesting Engine.

Simulates London Breakout trade execution across M15 and M5 timeframes with:
- Realistic conservative fill assumptions (stop loss wins on same-bar hit)
- Configurable transaction costs (spread, commission, slippage)
- Position sizing in lots based on account balance and risk %
- Chronological train / validation / test splits
- Multi-pair and multi-strategy support
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from app.strategies.base import BaseStrategy, TradeSignal
from app.strategies.breakout_retest import BreakoutRetestStrategy
from app.strategies.liquidity_sweep import LiquiditySweepStrategy
from .costs import CostModel
from .metrics import PerformanceMetrics, PerformanceSummary
from .split import DatasetSplitter

logger = logging.getLogger("backtest_engine")


def clock_minutes(series: pd.Series) -> pd.Series:
    """Extracts minutes from start of day."""
    return series.dt.hour * 60 + series.dt.minute


class BacktestEngine:
    """Reference event-driven backtesting engine for London Breakout systems."""

    def __init__(
        self,
        config: Dict[str, Any],
        cost_model: Optional[CostModel] = None,
        account_balance: float = 5000.0,
        risk_per_trade_pct: float = 0.25,
    ) -> None:
        self.config = config
        self.tz = config.get("timezone", "Europe/London")
        self.cost_model = cost_model or CostModel.from_config(config)
        self.account_balance = account_balance
        self.risk_pct = risk_per_trade_pct
        self.pip_size = float(config.get("strategy", {}).get("pip_size", config.get("pip_size", 0.0001)))

        sessions_cfg = config.get("sessions", config)
        flat_time_str = sessions_cfg.get("force_flat_time", "16:00")
        self.flat_time_min = int(flat_time_str[:2]) * 60 + int(flat_time_str[3:])

        strat_cfg = config.get("strategy", config)
        self.max_holding_hours = float(strat_cfg.get("max_holding_hours", 8.0))

    def prepare_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Localizes timestamps to London time and creates session calculation columns."""
        x = df.copy()
        if not pd.api.types.is_datetime64_any_dtype(x["timestamp"]):
            x["timestamp"] = pd.to_datetime(x["timestamp"], utc=True)
        elif x["timestamp"].dt.tz is None:
            x["timestamp"] = x["timestamp"].dt.tz_localize(timezone.utc)
        else:
            x["timestamp"] = x["timestamp"].dt.tz_convert(timezone.utc)

        x["local"] = x["timestamp"].dt.tz_convert(self.tz)
        x["date"] = x["local"].dt.date
        x["minute"] = clock_minutes(x["local"])
        x = x.sort_values("timestamp").reset_index(drop=True)
        return x

    def run(
        self,
        df: pd.DataFrame,
        strategy: BaseStrategy,
        symbol: str = "EURUSD",
        split_name: str = "full",
    ) -> Tuple[pd.DataFrame, PerformanceSummary]:
        """Runs the event-driven simulation for a prepared dataframe."""
        prepared = self.prepare_dataframe(df)
        trades: List[Dict[str, Any]] = []

        # Iterate strictly day by day in London local time
        for day, g in prepared.groupby("date", sort=True):
            g = g.reset_index(drop=True)

            # 1. Asian range calculation (00:00 - 07:00 London local)
            asian_range = strategy.calculate_asian_range(g)
            if asian_range is None or not asian_range.is_valid:
                continue

            # 2. Strategy evaluation (08:00 - 10:00 London local)
            signals = strategy.evaluate_day(g, asian_range, symbol=symbol)
            if not signals:
                continue

            signal = signals[0]  # Max 1 trade per day rule

            # 3. Simulate bar-by-bar execution from entry bar onward
            entry_time = signal.entry_time
            entry_matches = g[g["timestamp"] == entry_time]
            if entry_matches.empty:
                continue
            entry_idx = entry_matches.index[0]

            direction = signal.direction
            entry = signal.entry_price
            stop = signal.stop_loss
            target = signal.take_profit
            risk_price = signal.risk_price

            # Calculate lot sizing for $5k account at 0.25% risk ($12.50)
            risk_amount_usd = self.account_balance * (self.risk_pct / 100.0)
            pip_risk = risk_price / self.pip_size
            # For EURUSD and GBPUSD, 1 lot = $10 per pip
            raw_lots = risk_amount_usd / (pip_risk * 10.0) if pip_risk > 0 else 0.01
            lots = max(0.01, round(np.floor(raw_lots * 100) / 100.0, 2))

            # Entry timestamp for holding period tracking
            entry_timestamp = signal.entry_time
            max_hold_td = pd.Timedelta(hours=self.max_holding_hours)

            # Conservative bar-by-bar exit simulation
            exit_price: Optional[float] = None
            exit_reason: Optional[str] = None
            exit_time: Optional[pd.Timestamp] = None

            for j in range(entry_idx + 1, len(g)):
                row = g.loc[j]
                high_p = float(row["high"])
                low_p = float(row["low"])
                close_p = float(row["close"])
                bar_ts = row["timestamp"]

                if direction == 1:
                    stop_hit = (low_p <= stop)
                    target_hit = (high_p >= target)
                else:
                    stop_hit = (high_p >= stop)
                    target_hit = (low_p <= target)

                # Account for adverse gap slippage on stop loss
                open_p = float(row["open"])
                if direction == 1:
                    stop_fill = min(open_p, stop) if open_p < stop else stop
                else:
                    stop_fill = max(open_p, stop) if open_p > stop else stop

                # Conservative rule: if both stop and target touched in same bar, STOP WINS
                if stop_hit and target_hit:
                    exit_price, exit_reason = stop_fill, "stop_loss_same_bar"
                    exit_time = bar_ts
                    break
                elif stop_hit:
                    exit_price, exit_reason = stop_fill, "stop_loss"
                    exit_time = bar_ts
                    break
                elif target_hit:
                    exit_price, exit_reason = target, "take_profit"
                    exit_time = bar_ts
                    break

                # Check max holding period — evaluated at bar close.
                # Precedence: if the same bar triggers both the holding limit and the 16:00
                # session cutoff, the max_holding_hours exit takes priority (more conservative).
                elapsed = bar_ts - entry_timestamp
                if elapsed >= max_hold_td:
                    exit_price, exit_reason = close_p, "max_holding_period"
                    exit_time = bar_ts
                    break

                # Session force flat cutoff (16:00 London time)
                if row["minute"] >= self.flat_time_min:
                    exit_price, exit_reason = close_p, "time_exit_1600"
                    exit_time = bar_ts
                    break

            if exit_price is None:
                last_row = g.iloc[-1]
                exit_price = float(last_row["close"])
                exit_reason = "eod_force_exit"
                exit_time = last_row["timestamp"]

            # Calculate P&L metrics
            gross_r = direction * (exit_price - entry) / risk_price
            cost_details = self.cost_model.calculate_trade_costs(risk_price=risk_price, position_lots=lots)
            net_r = gross_r - cost_details.cost_in_r
            dollar_pnl = (net_r * risk_amount_usd)

            trades.append({
                "symbol": symbol,
                "strategy_id": strategy.strategy_id,
                "split": split_name,
                "date": str(day),
                "direction": "long" if direction == 1 else "short",
                "asian_high": asian_range.high,
                "asian_low": asian_range.low,
                "asian_range_pips": round(asian_range.range_pips, 2),
                "breakout_time": signal.breakout_time.isoformat() if signal.breakout_time else None,
                "entry_time": signal.entry_time.isoformat(),
                "entry": round(entry, 5),
                "stop": round(stop, 5),
                "target": round(target, 5),
                "risk_pips": round(pip_risk, 2),
                "lots": lots,
                "exit_time": pd.Timestamp(exit_time).isoformat(),
                "exit": round(exit_price, 5),
                "exit_reason": exit_reason,
                "gross_r": round(gross_r, 4),
                "cost_r": cost_details.cost_in_r,
                "net_r": round(net_r, 4),
                "cost_pips": cost_details.total_cost_pips,
                "commission_usd": cost_details.commission_usd,
                "dollar_pnl": round(dollar_pnl, 2),
            })

        trades_df = pd.DataFrame(trades)
        if not trades_df.empty:
            trades_df["equity_r"] = trades_df["net_r"].cumsum()
            trades_df["equity_usd"] = self.account_balance + trades_df["dollar_pnl"].cumsum()

        summary = PerformanceMetrics.calculate(
            trades_df=trades_df,
            symbol=symbol,
            strategy_id=strategy.strategy_id,
            split_name=split_name,
        )

        return trades_df, summary

    def run_with_splits(
        self,
        df: pd.DataFrame,
        strategy: BaseStrategy,
        symbol: str = "EURUSD",
    ) -> Dict[str, Tuple[pd.DataFrame, PerformanceSummary]]:
        """Runs backtest across Train (60%), Validation (20%), and Test (20%) partitions."""
        prepared = self.prepare_dataframe(df)
        splitter = DatasetSplitter(
            train_ratio=self.config.get("split", {}).get("train_pct", 0.60),
            validation_ratio=self.config.get("split", {}).get("validation_pct", 0.20),
            test_ratio=self.config.get("split", {}).get("test_pct", 0.20),
        )
        splits = splitter.split(prepared, date_column="date")

        results = {}
        for name, split_df in [("train", splits.train_df), ("validation", splits.validation_df), ("test", splits.test_df)]:
            tdf, summary = self.run(split_df, strategy, symbol=symbol, split_name=name)
            results[name] = (tdf, summary)

        # Also run full combined
        tdf_full, summary_full = self.run(prepared, strategy, symbol=symbol, split_name="full")
        results["full"] = (tdf_full, summary_full)
        return results


def main():
    parser = argparse.ArgumentParser(description="London Breakout Research Backtester")
    parser.add_argument("--symbol", default="EURUSD", choices=["EURUSD", "GBPUSD"])
    parser.add_argument("--strategy", default="LB-BO-01", choices=["LB-BO-01", "LB-SWEEP-01"])
    parser.add_argument("--input", default="data/processed/EURUSD_M15.csv")
    parser.add_argument("--config", default="config/default_config.json")
    parser.add_argument("--out", default="reports/run")
    parser.add_argument("--split", action="store_true", help="Run chronological 60/20/20 train/val/test splits")
    args = parser.parse_args()

    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
    df = pd.read_csv(args.input)

    engine = BacktestEngine(config=cfg)
    strategy = BreakoutRetestStrategy(config=cfg) if args.strategy == "LB-BO-01" else LiquiditySweepStrategy(config=cfg)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.split:
        results = engine.run_with_splits(df, strategy, symbol=args.symbol)
        for sname, (tdf, summary) in results.items():
            s_out = out_dir / sname
            s_out.mkdir(parents=True, exist_ok=True)
            tdf.to_csv(s_out / "trades.csv", index=False)
            (s_out / "summary.json").write_text(json.dumps(summary.metrics_dict, indent=2), encoding="utf-8")
        print("Completed split backtest:")
        for sname, (_, summary) in results.items():
            print(f"[{sname.upper()}] Trades: {summary.total_trades}, Net R: {summary.total_net_r}, Win%: {summary.win_rate_pct}%")
    else:
        trades_df, summary = engine.run(df, strategy, symbol=args.symbol)
        trades_df.to_csv(out_dir / "trades.csv", index=False)
        (out_dir / "summary.json").write_text(json.dumps(summary.metrics_dict, indent=2), encoding="utf-8")
        print(json.dumps(summary.metrics_dict, indent=2))


if __name__ == "__main__":
    main()
