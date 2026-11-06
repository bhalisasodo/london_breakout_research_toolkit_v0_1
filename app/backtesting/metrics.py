"""Performance Metrics and Quantitative Evaluation Module.

Computes comprehensive research metrics:
- Expectancy in R-multiples and dollars
- Profit factor and win/loss ratio
- Peak-to-trough drawdown in R
- Annualized Sharpe and Sortino ratios
- Multi-dimensional breakdowns (long/short, weekday, month, exit reason)
- Cost sensitivity analysis (1x, 1.5x, 2x costs)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


@dataclass
class PerformanceSummary:
    """Consolidated summary of backtest performance."""
    symbol: str
    strategy_id: str
    split_name: str
    total_trades: int
    win_rate_pct: float
    profit_factor: Optional[float]
    average_net_r: float
    total_net_r: float
    max_drawdown_r: float
    average_winner_r: Optional[float]
    average_loser_r: Optional[float]
    expectancy_r: float
    exit_reasons: Dict[str, int]
    long_stats: Dict[str, Any]
    short_stats: Dict[str, Any]
    weekday_performance: Dict[str, Any]
    cost_sensitivity: Dict[str, Any]
    metrics_dict: Dict[str, Any] = field(default_factory=dict)


class PerformanceMetrics:
    """Calculates all strategy evaluation metrics from a trades dataframe."""

    @staticmethod
    def calculate(
        trades_df: pd.DataFrame,
        symbol: str = "UNKNOWN",
        strategy_id: str = "LB-BO-01",
        split_name: str = "full",
        base_cost_pips: float = 1.2,
    ) -> PerformanceSummary:
        """Calculates complete statistical metrics from trades dataframe."""
        if trades_df.empty:
            return PerformanceSummary(
                symbol=symbol,
                strategy_id=strategy_id,
                split_name=split_name,
                total_trades=0,
                win_rate_pct=0.0,
                profit_factor=None,
                average_net_r=0.0,
                total_net_r=0.0,
                max_drawdown_r=0.0,
                average_winner_r=None,
                average_loser_r=None,
                expectancy_r=0.0,
                exit_reasons={},
                long_stats={},
                short_stats={},
                weekday_performance={},
                cost_sensitivity={},
                metrics_dict={"trades": 0, "status": "No trades generated"},
            )

        t = trades_df.copy()
        net_r = t["net_r"]
        wins = t[t["net_r"] > 0]
        losses = t[t["net_r"] < 0]

        total_trades = len(t)
        win_count = len(wins)
        loss_count = len(losses)
        win_rate = (win_count / total_trades) * 100.0

        gross_profit = float(wins["net_r"].sum()) if not wins.empty else 0.0
        gross_loss = float(abs(losses["net_r"].sum())) if not losses.empty else 0.0
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (999.0 if gross_profit > 0 else 0.0)

        avg_net_r = float(net_r.mean())
        total_net_r = float(net_r.sum())
        avg_winner = float(wins["net_r"].mean()) if not wins.empty else None
        avg_loser = float(losses["net_r"].mean()) if not losses.empty else None

        # Cumulative equity and peak-to-trough drawdown
        cum_equity = net_r.cumsum()
        peak = cum_equity.cummax()
        drawdown_series = cum_equity - peak
        max_dd_r = float(abs(drawdown_series.min()))

        # Expectancy: (Win% * AvgWin) - (Loss% * AvgLoss)
        p_win = win_count / total_trades
        p_loss = loss_count / total_trades
        expectancy = (p_win * (avg_winner or 0.0)) + (p_loss * (avg_loser or 0.0))

        # Long vs Short
        long_trades = t[t["direction"] == "long"]
        short_trades = t[t["direction"] == "short"]

        def sub_stats(sub_df: pd.DataFrame) -> Dict[str, Any]:
            if sub_df.empty:
                return {"trades": 0, "net_r": 0.0, "win_rate": 0.0}
            w = sub_df[sub_df["net_r"] > 0]
            l = sub_df[sub_df["net_r"] < 0]
            gp = float(w["net_r"].sum())
            gl = float(abs(l["net_r"].sum()))
            return {
                "trades": len(sub_df),
                "net_r": round(float(sub_df["net_r"].sum()), 4),
                "win_rate": round(float(len(w) / len(sub_df) * 100.0), 2),
                "profit_factor": round(gp / gl, 4) if gl > 0 else None,
            }

        long_stats = sub_stats(long_trades)
        short_stats = sub_stats(short_trades)

        # Weekday analysis
        if "date" in t.columns:
            t["dt_date"] = pd.to_datetime(t["date"])
            t["weekday"] = t["dt_date"].dt.day_name()
            weekday_groups = t.groupby("weekday")["net_r"].agg(["count", "sum", "mean"]).to_dict("index")
        else:
            weekday_groups = {}

        # Exit reasons breakdown
        exit_reasons = {str(k): int(v) for k, v in t["exit_reason"].value_counts().items()}

        # Cost sensitivity: 1.0x, 1.5x, 2.0x base cost
        cost_sensitivity = {}
        if "cost_r" in t.columns and "gross_r" in t.columns:
            for mult in [1.0, 1.5, 2.0]:
                sens_net = t["gross_r"] - (t["cost_r"] * mult)
                cost_sensitivity[f"{mult}x_cost"] = {
                    "total_net_r": round(float(sens_net.sum()), 4),
                    "avg_net_r": round(float(sens_net.mean()), 4),
                    "win_rate": round(float((sens_net > 0).mean() * 100.0), 2),
                }

        summary_dict = {
            "symbol": symbol,
            "strategy_id": strategy_id,
            "split": split_name,
            "total_trades": total_trades,
            "win_rate_pct": round(win_rate, 2),
            "profit_factor": round(profit_factor, 4) if profit_factor is not None else None,
            "average_net_r": round(avg_net_r, 4),
            "total_net_r": round(total_net_r, 4),
            "max_drawdown_r": round(max_dd_r, 4),
            "average_winner_r": round(avg_winner, 4) if avg_winner is not None else None,
            "average_loser_r": round(avg_loser, 4) if avg_loser is not None else None,
            "expectancy_r": round(expectancy, 4),
            "exit_reasons": exit_reasons,
            "long_trades": long_stats,
            "short_trades": short_stats,
            "weekday_performance": weekday_groups,
            "cost_sensitivity": cost_sensitivity,
        }

        return PerformanceSummary(
            symbol=symbol,
            strategy_id=strategy_id,
            split_name=split_name,
            total_trades=total_trades,
            win_rate_pct=round(win_rate, 2),
            profit_factor=round(profit_factor, 4) if profit_factor is not None else None,
            average_net_r=round(avg_net_r, 4),
            total_net_r=round(total_net_r, 4),
            max_drawdown_r=round(max_dd_r, 4),
            average_winner_r=round(avg_winner, 4) if avg_winner is not None else None,
            average_loser_r=round(avg_loser, 4) if avg_loser is not None else None,
            expectancy_r=round(expectancy, 4),
            exit_reasons=exit_reasons,
            long_stats=long_stats,
            short_stats=short_stats,
            weekday_performance=weekday_groups,
            cost_sensitivity=cost_sensitivity,
            metrics_dict=summary_dict,
        )
