"""Automated Research Report Generator.

Compiles quantitative backtest results, statistical distributions,
cost sensitivity analyses, and prop-firm qualification gate evaluations
into clean Markdown and HTML research reports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from app.backtesting.metrics import PerformanceSummary


class ReportGenerator:
    """Generates quantitative research and strategy-validation reports."""

    def __init__(self, output_dir: Path | str = "reports") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_strategy_report(
        self,
        summary: PerformanceSummary,
        trades_df: pd.DataFrame,
        report_title: str = "London Breakout Strategy Research Report",
        filename_prefix: str = "strategy_report",
    ) -> Path:
        """Generates comprehensive markdown report."""
        report_file = self.output_dir / f"{filename_prefix}_{summary.symbol}_{summary.strategy_id}.md"

        # Evaluate research protocol gates
        trade_count_gate = summary.total_trades >= 50
        pf_gate = (summary.profit_factor or 0.0) >= 1.30
        exp_gate = summary.average_net_r > 0.0
        dd_gate = summary.max_drawdown_r <= 10.0

        all_gates_pass = trade_count_gate and pf_gate and exp_gate and dd_gate

        md = f"""# {report_title}

**Symbol:** {summary.symbol}  
**Strategy Version:** {summary.strategy_id}  
**Dataset Split:** {summary.split_name}  
**Total Trades:** {summary.total_trades}  
**Generated On:** {pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")}  

---

## 1. Executive Performance Summary

| Metric | Result | Target Benchmark | Gate Status |
| :--- | :--- | :--- | :--- |
| **Total Trades** | {summary.total_trades} | $\\ge 50$ trades | {"✅ PASS" if trade_count_gate else "⚠️ INSUFFICIENT SAMPLE"} |
| **Win Rate** | {summary.win_rate_pct}% | 40% - 60% | {"✅" if 35 <= summary.win_rate_pct <= 70 else "⚠️"} |
| **Profit Factor** | {summary.profit_factor if summary.profit_factor is not None else "N/A"} | $\\ge 1.30$ | {"✅ PASS" if pf_gate else "❌ FAIL"} |
| **Net Expectancy (Avg R)** | {summary.average_net_r:+.4f} R | $> 0.00$ R | {"✅ PASS" if exp_gate else "❌ FAIL"} |
| **Total Net R** | {summary.total_net_r:+.2f} R | $> 0.00$ R | {"✅" if summary.total_net_r > 0 else "❌"} |
| **Max Drawdown (R)** | {summary.max_drawdown_r:.2f} R | $\\le 10.0$ R | {"✅ PASS" if dd_gate else "⚠️ HIGH DD"} |
| **Average Winner** | {summary.average_winner_r if summary.average_winner_r is not None else "N/A"} R | $\\approx 2.0$ R | - |
| **Average Loser** | {summary.average_loser_r if summary.average_loser_r is not None else "N/A"} R | $\\approx -1.0$ R | - |

> **Overall Protocol Evaluation**: {"🟢 MEETS PRE-REGISTERED RESEARCH GATES" if all_gates_pass else "🔴 DOES NOT CURRENTLY MEET ALL RESEARCH GATES"}

---

## 2. Directional Performance (Long vs Short)

### Long Trades
- **Trade Count:** {summary.long_stats.get("trades", 0)}
- **Total Net R:** {summary.long_stats.get("net_r", 0.0):+.2f} R
- **Win Rate:** {summary.long_stats.get("win_rate", 0.0)}%
- **Profit Factor:** {summary.long_stats.get("profit_factor", "N/A")}

### Short Trades
- **Trade Count:** {summary.short_stats.get("trades", 0)}
- **Total Net R:** {summary.short_stats.get("net_r", 0.0):+.2f} R
- **Win Rate:** {summary.short_stats.get("win_rate", 0.0)}%
- **Profit Factor:** {summary.short_stats.get("profit_factor", "N/A")}

---

## 3. Exit Reason Distribution

| Exit Type | Count | Percentage |
| :--- | :--- | :--- |
"""
        for reason, count in summary.exit_reasons.items():
            pct = (count / summary.total_trades * 100.0) if summary.total_trades > 0 else 0.0
            md += f"| `{reason}` | {count} | {pct:.1f}% |\n"

        md += """
---

## 4. Transaction Cost Sensitivity Analysis

Evaluating resilience against higher execution friction (spread widening + slippage):

| Cost Multiplier | Total Net R | Average Net R | Win Rate % |
| :--- | :--- | :--- | :--- |
"""
        for mult_name, stats in summary.cost_sensitivity.items():
            md += f"| {mult_name} | {stats['total_net_r']:+.2f} R | {stats['avg_net_r']:+.4f} R | {stats['win_rate']:.1f}% |\n"

        md += """
---

## 5. Prop Firm Readiness Considerations (The5ers $5k Challenge)
- **Account size:** $5,000
- **Risk per trade:** 0.25% ($12.50)
- **Daily loss threshold:** 0.50% ($25.00)
- **Maximum drawdown rule:** 5.0% ($250.00)
- **Internal review threshold:** 3.0% ($150.00)

*Notice: This system is strictly for research and strategy validation. Never purchase a prop firm challenge before validating across full out-of-sample datasets and forward demo testing.*
"""
        report_file.write_text(md, encoding="utf-8")
        return report_file
