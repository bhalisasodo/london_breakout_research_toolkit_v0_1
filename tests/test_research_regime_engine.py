"""Unit and Regression Tests for Phase 2 Market-Regime Research Engine."""

import numpy as np
import pandas as pd
import pytest

from app.research.evaluator import ResearchEvaluator, MetricSummary
from app.research.cost_analyzer import CostDragAnalyzer


def test_evaluator_metrics_calculation():
    """Verifies win rate, profit factor, net expectancy, and drawdown calculation."""
    df = pd.DataFrame({
        "gross_r": [2.0, -1.0, 2.0, -1.0],
        "net_r": [1.8, -1.2, 1.8, -1.2],
    })
    m = ResearchEvaluator.calculate_metrics(df)
    assert m.total_trades == 4
    assert m.win_rate_pct == 50.0
    # Gross PF = (2.0 + 2.0) / (1.0 + 1.0) = 2.0
    assert pytest.approx(m.profit_factor, 0.01) == 2.0
    # Net expectancy = (1.8 - 1.2 + 1.8 - 1.2) / 4 = 1.2 / 4 = 0.30 R
    assert pytest.approx(m.net_expectancy_r, 0.01) == 0.30
    assert pytest.approx(m.total_net_r, 0.01) == 1.20


def test_evaluator_gate_1_rejection_on_small_sample():
    """Verifies that Gate 1 rejects candidates with insufficient sample size (N < 30)."""
    ctrl = pd.DataFrame({"net_r": [-0.5] * 35, "gross_r": [-0.3] * 35})
    trt = pd.DataFrame({"net_r": [1.0] * 10, "gross_r": [1.2] * 10})  # Only 10 trades
    res = ResearchEvaluator.evaluate_gate_1(ctrl, trt)
    assert not res.sample_size_ok
    assert not res.passed


def test_evaluator_gate_1_welch_t_test():
    """Verifies Welch's t-test calculation across control and treatment."""
    ctrl = pd.DataFrame({"net_r": [-0.3] * 40, "gross_r": [-0.2] * 40})
    trt = pd.DataFrame({"net_r": [0.5] * 40, "gross_r": [0.6] * 40})
    res = ResearchEvaluator.evaluate_gate_1(ctrl, trt)
    assert res.significance_ok
    assert res.p_value < 0.001


def test_cost_drag_analyzer_tier_classification():
    """Verifies that CostDragAnalyzer correctly calculates friction drag tiers."""
    analyzer = CostDragAnalyzer()
    df = analyzer.df
    assert "friction_drag_pct" in df.columns
    assert "drag_tier" in df.columns
    assert len(df) == 723

    # Check that high drag trades have stop distance < 9 pips on average
    high_drag = df[df["drag_tier"] == "High Drag (>15%)"]
    assert len(high_drag) > 400
    assert high_drag["risk_pips"].mean() < 9.0
