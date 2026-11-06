"""Statistical Evaluation and Gating Framework for Phase 2 Research.

Implements Gate 1 (Development) and Gate 2 (Validation) quantitative checks
including Welch's t-test, expectancy shifts, and drawdown calculations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class MetricSummary:
    total_trades: int
    win_rate_pct: float
    profit_factor: float
    net_expectancy_r: float
    total_net_r: float
    max_drawdown_r: float
    avg_winner_r: float
    avg_loser_r: float


@dataclass
class Gate1Result:
    passed: bool
    sample_size_ok: bool
    expectancy_shift_ok: bool
    absolute_expectancy_ok: bool
    profit_factor_ok: bool
    significance_ok: bool
    drawdown_reduction_ok: bool
    p_value: float
    details: Dict[str, Any]


@dataclass
class Gate2Result:
    passed: bool
    sample_size_ok: bool
    positive_expectancy_ok: bool
    profit_factor_ok: bool
    drawdown_containment_ok: bool
    consistency_ok: bool
    details: Dict[str, Any]


class ResearchEvaluator:
    """Computes statistical metrics and evaluates pre-registered decision gates."""

    @staticmethod
    def calculate_metrics(trades_df: pd.DataFrame) -> MetricSummary:
        """Calculates performance summary metrics from a trade ledger DataFrame."""
        if trades_df.empty:
            return MetricSummary(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        n = len(trades_df)
        net_r = trades_df["net_r"].to_numpy()
        gross_r = trades_df["gross_r"].to_numpy() if "gross_r" in trades_df.columns else net_r

        wins = net_r[net_r > 0]
        losses = net_r[net_r <= 0]
        win_count = len(wins)
        win_rate = (win_count / n) * 100.0

        gross_wins = gross_r[gross_r > 0]
        gross_losses = gross_r[gross_r < 0]
        sum_gross_wins = np.sum(gross_wins) if len(gross_wins) > 0 else 0.0
        sum_gross_losses = abs(np.sum(gross_losses)) if len(gross_losses) > 0 else 0.0

        if sum_gross_losses > 0:
            pf = sum_gross_wins / sum_gross_losses
        else:
            pf = float("inf") if sum_gross_wins > 0 else 0.0

        total_r = float(np.sum(net_r))
        exp_r = total_r / n

        avg_w = float(np.mean(wins)) if len(wins) > 0 else 0.0
        avg_l = float(np.mean(losses)) if len(losses) > 0 else 0.0

        # Drawdown in R
        equity = np.cumsum(net_r)
        peak = np.maximum.accumulate(equity)
        drawdown = peak - equity
        max_dd = float(np.max(drawdown)) if len(drawdown) > 0 else 0.0

        return MetricSummary(
            total_trades=n,
            win_rate_pct=round(win_rate, 2),
            profit_factor=round(pf, 4),
            net_expectancy_r=round(exp_r, 4),
            total_net_r=round(total_r, 2),
            max_drawdown_r=round(max_dd, 2),
            avg_winner_r=round(avg_w, 4),
            avg_loser_r=round(avg_l, 4),
        )

    @staticmethod
    def evaluate_gate_1(
        control_df: pd.DataFrame,
        treatment_df: pd.DataFrame,
    ) -> Gate1Result:
        """Evaluates Gate 1 on the 60% Training split."""
        c_m = ResearchEvaluator.calculate_metrics(control_df)
        t_m = ResearchEvaluator.calculate_metrics(treatment_df)

        sample_ok = t_m.total_trades >= 30
        delta_exp = t_m.net_expectancy_r - c_m.net_expectancy_r
        exp_shift_ok = delta_exp >= 0.10
        abs_exp_ok = t_m.net_expectancy_r >= -0.05
        pf_ok = t_m.profit_factor >= 1.05

        # Welch's t-test
        if len(control_df) >= 2 and len(treatment_df) >= 2:
            t_stat, p_val = stats.ttest_ind(
                treatment_df["net_r"].dropna(),
                control_df["net_r"].dropna(),
                equal_var=False,
                alternative="greater",
            )
        else:
            p_val = 1.0

        sig_ok = p_val < 0.05

        dd_reduction = (c_m.max_drawdown_r - t_m.max_drawdown_r) / c_m.max_drawdown_r if c_m.max_drawdown_r > 0 else 0.0
        dd_ok = dd_reduction >= 0.25

        passed = sample_ok and exp_shift_ok and abs_exp_ok and pf_ok and sig_ok and dd_ok

        details = {
            "control": c_m.__dict__,
            "treatment": t_m.__dict__,
            "delta_expectancy_r": round(delta_exp, 4),
            "p_value": round(float(p_val), 5),
            "dd_reduction_pct": round(dd_reduction * 100.0, 2),
        }

        return Gate1Result(
            passed=passed,
            sample_size_ok=sample_ok,
            expectancy_shift_ok=exp_shift_ok,
            absolute_expectancy_ok=abs_exp_ok,
            profit_factor_ok=pf_ok,
            significance_ok=sig_ok,
            drawdown_reduction_ok=dd_ok,
            p_value=float(p_val),
            details=details,
        )

    @staticmethod
    def evaluate_gate_2(
        train_treatment_df: pd.DataFrame,
        val_treatment_df: pd.DataFrame,
    ) -> Gate2Result:
        """Evaluates Gate 2 on the 20% Validation split (Single-Pass Out-of-Sample)."""
        tr_m = ResearchEvaluator.calculate_metrics(train_treatment_df)
        v_m = ResearchEvaluator.calculate_metrics(val_treatment_df)

        sample_ok = v_m.total_trades >= 15
        pos_exp_ok = v_m.net_expectancy_r > 0.00
        pf_ok = v_m.profit_factor >= 1.25
        dd_ok = v_m.max_drawdown_r <= 12.0

        consistency = (v_m.profit_factor / tr_m.profit_factor) if tr_m.profit_factor > 0 else 0.0
        consistency_ok = consistency >= 0.75

        passed = sample_ok and pos_exp_ok and pf_ok and dd_ok and consistency_ok

        details = {
            "train_treatment": tr_m.__dict__,
            "val_treatment": v_m.__dict__,
            "consistency_ratio": round(consistency, 4),
        }

        return Gate2Result(
            passed=passed,
            sample_size_ok=sample_ok,
            positive_expectancy_ok=pos_exp_ok,
            profit_factor_ok=pf_ok,
            drawdown_containment_ok=dd_ok,
            consistency_ok=consistency_ok,
            details=details,
        )
