"""London Breakout Research Backtester (CLI Wrapper).

Provides full backward-compatibility with the starter toolkit CLI while
leveraging the modern, modular BacktestEngine with transaction costs,
position sizing, and chronological dataset splitting.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

from app.backtesting.engine import BacktestEngine
from app.strategies.breakout_retest import BreakoutRetestStrategy
from app.strategies.liquidity_sweep import LiquiditySweepStrategy
from app.data.cleaner import DataCleaner


def load_data(path: str | Path) -> pd.DataFrame:
    """Loads and standardizes input OHLC CSV data."""
    cleaner = DataCleaner()
    df = pd.read_csv(path)
    clean_df, report = cleaner.clean_dataframe(df)
    if not report.is_valid:
        raise ValueError(f"Data validation failed: {report.issues}")
    return clean_df


def run_backtest(df: pd.DataFrame, cfg: dict, symbol: str):
    """Executes backtest using the reference BacktestEngine."""
    engine = BacktestEngine(config=cfg)
    strategy = BreakoutRetestStrategy(config=cfg)
    trades_df, summary = engine.run(df, strategy, symbol=symbol)
    return trades_df, summary.metrics_dict


def main():
    ap = argparse.ArgumentParser(description="London Breakout M15/M5 Research Backtester")
    ap.add_argument("--symbol", required=True, choices=["EURUSD", "GBPUSD"])
    ap.add_argument("--strategy", default="LB-BO-01", choices=["LB-BO-01", "LB-SWEEP-01"])
    ap.add_argument("--input", required=True)
    ap.add_argument("--config", default="config/default_config.json")
    ap.add_argument("--out", default="reports/run")
    ap.add_argument("--split", action="store_true", help="Execute 60/20/20 train/val/test splits")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}

    df = load_data(args.input)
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
        print(f"Completed split backtest for {args.symbol} {args.strategy}:")
        for sname, (_, summary) in results.items():
            print(f"[{sname.upper()}] Trades: {summary.total_trades}, Net R: {summary.total_net_r:+.2f}, Win%: {summary.win_rate_pct}%")
    else:
        trades_df, summary = engine.run(df, strategy, symbol=args.symbol)
        trades_df.to_csv(out_dir / "trades.csv", index=False)
        (out_dir / "summary.json").write_text(json.dumps(summary.metrics_dict, indent=2), encoding="utf-8")

        if not trades_df.empty:
            trades_df[["date", "net_r"]].to_csv(out_dir / "equity_curve.csv", index=False)
            plt.figure(figsize=(9, 5))
            plt.plot(range(1, len(trades_df) + 1), trades_df["equity_r"], label="Cumulative Net R", color="forestgreen")
            plt.xlabel("Trade Number")
            plt.ylabel("Cumulative Net R")
            plt.title(f"{args.symbol} {args.strategy} — Equity Progression (Net R)")
            plt.grid(True, linestyle="--", alpha=0.5)
            plt.tight_layout()
            plt.savefig(out_dir / "equity_curve.png", dpi=150)
            plt.close()

        print(json.dumps(summary.metrics_dict, indent=2))


if __name__ == "__main__":
    main()
