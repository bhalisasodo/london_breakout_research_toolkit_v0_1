"""Unit tests for the Risk Management & Position Sizing Calculator."""

import pytest
from app.risk.calculator import RiskCalculator, RiskProfile


def test_the5ers_5k_sizing_exact_metrics():
    """Validates position sizing for The5ers $5k account with 0.25% risk."""
    profile = RiskProfile(
        account_balance=5000.0,
        risk_per_trade_pct=0.25,
        daily_loss_limit_pct=0.50,
        drawdown_review_pct=3.00,
        reward_to_risk=2.0,
        commission_per_lot_round_turn=6.0,
    )
    calculator = RiskCalculator(profile=profile)

    # Trade: EURUSD Long, entry = 1.08500, SL = 1.08350 (15 pips risk)
    # Expected:
    # Target Risk = $12.50
    # Pip value = $10.00 / lot
    # Raw lots = 12.50 / (15 * 10) = 0.0833... -> 0.08 lots
    # Actual risk = 0.08 * 15 * 10 = $12.00 (0.24%)
    result = calculator.calculate_position(
        symbol="EURUSD",
        direction="LONG",
        entry_price=1.08500,
        stop_loss=1.08350,
        assumed_spread_pips=0.8,
    )

    assert result.stop_distance_pips == pytest.approx(15.0, rel=1e-2)
    assert result.risk_amount_usd == 12.50
    assert result.recommended_lots == 0.08
    assert result.actual_risk_usd == 12.00
    assert result.actual_risk_pct == pytest.approx(0.24, rel=1e-2)
    assert result.take_profit == pytest.approx(1.08800, rel=1e-5)
    assert result.daily_loss_limit_usd == 25.00
    assert result.drawdown_review_usd == 150.00


def test_correlated_exposure_detection():
    """Validates warning when stacking EURUSD and GBPUSD positions in same USD direction."""
    calculator = RiskCalculator()

    open_positions = [
        {"symbol": "EURUSD", "direction": "long", "risk_usd": 12.50}
    ]

    # Proposing GBPUSD long (also short USD) -> Correlated exposure
    check = calculator.check_correlated_exposure(
        open_positions=open_positions,
        new_symbol="GBPUSD",
        new_direction="long",
    )

    assert check["is_correlated_stack"] is True
    assert check["warning"] is not None

    # Proposing GBPUSD short (long USD) -> Hedged/Neutral
    check_neutral = calculator.check_correlated_exposure(
        open_positions=open_positions,
        new_symbol="GBPUSD",
        new_direction="short",
    )
    assert check_neutral["is_correlated_stack"] is False
