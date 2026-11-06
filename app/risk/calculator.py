"""Risk Management and Position Sizing Calculator.

Specifically calibrated for funded account research (The5ers $5,000 challenge):
- 0.25% risk per trade ($12.50)
- 0.50% daily loss limit ($25.00)
- 3.00% internal drawdown review threshold ($150.00)
- 2:1 Reward-to-Risk target
- Position sizing in lots with broker step rounding
- Correlated USD exposure tracking
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class RiskProfile:
    """Risk configuration parameters."""
    account_balance: float = 5000.0
    risk_per_trade_pct: float = 0.25
    daily_loss_limit_pct: float = 0.50
    drawdown_review_pct: float = 3.00
    reward_to_risk: float = 2.0
    commission_per_lot_round_turn: float = 6.0
    lot_size_units: float = 100000.0
    min_lot: float = 0.01
    lot_step: float = 0.01


@dataclass
class SizingResult:
    """Detailed position sizing and risk computation."""
    symbol: str
    direction: str
    entry_price: float
    stop_loss: float
    take_profit: float
    stop_distance_pips: float
    pip_value_usd_per_lot: float
    risk_amount_usd: float
    recommended_lots: float
    actual_risk_usd: float
    actual_risk_pct: float
    estimated_commission_usd: float
    estimated_spread_usd: float
    total_friction_usd: float
    potential_profit_usd: float
    potential_loss_usd: float
    net_reward_risk_ratio: float
    daily_loss_limit_usd: float
    drawdown_review_usd: float
    warnings: List[str] = field(default_factory=list)


class RiskCalculator:
    """Calculates position sizing and enforces prop-firm research risk boundaries."""

    def __init__(self, profile: Optional[RiskProfile] = None) -> None:
        self.profile = profile or RiskProfile()

    def calculate_pip_value(self, symbol: str, current_price: float = 1.0) -> float:
        """Calculates USD pip value for a standard 1.0 lot.

        For EURUSD and GBPUSD (where USD is quote currency):
        Pip value = 100,000 * 0.0001 = $10.00 per standard lot.
        """
        symbol_clean = symbol.upper().replace("/", "")
        pip_size = 0.0001 if "JPY" not in symbol_clean else 0.01
        contract_size = self.profile.lot_size_units

        if symbol_clean.endswith("USD"):
            return contract_size * pip_size  # $10.00
        elif symbol_clean.startswith("USD"):
            # E.g. USDJPY or USDCAD: pip value in USD = (contract * pip) / current_price
            return (contract_size * pip_size) / current_price if current_price > 0 else 10.0
        else:
            # Cross pair approximation
            return 10.0

    def calculate_position(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        stop_loss: float,
        assumed_spread_pips: float = 0.8,
        existing_open_usd_risk: float = 0.0,
    ) -> SizingResult:
        """Computes exact lot sizing and cost breakdown for a proposed trade."""
        symbol_clean = symbol.upper().replace("/", "")
        pip_size = 0.0001 if "JPY" not in symbol_clean else 0.01

        # Stop distance in pips
        stop_distance = abs(entry_price - stop_loss)
        stop_pips = stop_distance / pip_size
        if stop_pips <= 0:
            raise ValueError("Stop loss cannot be identical to entry price.")

        # Account risk limits
        balance = self.profile.account_balance
        target_risk_usd = balance * (self.profile.risk_per_trade_pct / 100.0)
        daily_loss_usd = balance * (self.profile.daily_loss_limit_pct / 100.0)
        drawdown_review_usd = balance * (self.profile.drawdown_review_pct / 100.0)

        pip_val_per_lot = self.calculate_pip_value(symbol_clean, entry_price)

        # Raw lot calculation: Target Risk / (Stop Pips * Pip Value per Lot)
        risk_per_lot = stop_pips * pip_val_per_lot
        raw_lots = target_risk_usd / risk_per_lot if risk_per_lot > 0 else self.profile.min_lot

        # Round down to nearest broker step to prevent over-risking
        step = self.profile.lot_step
        recommended_lots = float(int(raw_lots / step) * step)
        recommended_lots = max(self.profile.min_lot, round(recommended_lots, 2))

        # Actual risk and reward calculations
        actual_risk_usd = recommended_lots * stop_pips * pip_val_per_lot
        actual_risk_pct = (actual_risk_usd / balance) * 100.0

        target_price = (
            entry_price + (stop_distance * self.profile.reward_to_risk)
            if direction.lower() == "long"
            else entry_price - (stop_distance * self.profile.reward_to_risk)
        )

        gross_profit_usd = recommended_lots * (stop_pips * self.profile.reward_to_risk) * pip_val_per_lot

        # Costs
        comm_usd = recommended_lots * self.profile.commission_per_lot_round_turn
        spread_usd = recommended_lots * assumed_spread_pips * pip_val_per_lot
        total_friction = comm_usd + spread_usd

        net_profit_usd = gross_profit_usd - total_friction
        net_loss_usd = actual_risk_usd + total_friction
        net_rr = net_profit_usd / net_loss_usd if net_loss_usd > 0 else 0.0

        # Safety & rule warnings
        warnings = []
        if actual_risk_usd > target_risk_usd * 1.05:
            warnings.append(f"Actual risk (${actual_risk_usd:.2f}) exceeds target (${target_risk_usd:.2f}) due to minimum lot constraints.")

        combined_usd_risk = existing_open_usd_risk + actual_risk_usd
        if combined_usd_risk > daily_loss_usd:
            warnings.append(
                f"Combined risk (${combined_usd_risk:.2f}) breaches daily loss limit (${daily_loss_usd:.2f}). Reduce size or cancel setup."
            )

        if stop_pips < 5.0:
            warnings.append(f"Very tight stop ({stop_pips:.1f} pips). High vulnerability to broker spread widening.")

        return SizingResult(
            symbol=symbol_clean,
            direction=direction.upper(),
            entry_price=round(entry_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=round(target_price, 5),
            stop_distance_pips=round(stop_pips, 1),
            pip_value_usd_per_lot=round(pip_val_per_lot, 2),
            risk_amount_usd=round(target_risk_usd, 2),
            recommended_lots=recommended_lots,
            actual_risk_usd=round(actual_risk_usd, 2),
            actual_risk_pct=round(actual_risk_pct, 3),
            estimated_commission_usd=round(comm_usd, 2),
            estimated_spread_usd=round(spread_usd, 2),
            total_friction_usd=round(total_friction, 2),
            potential_profit_usd=round(net_profit_usd, 2),
            potential_loss_usd=round(net_loss_usd, 2),
            net_reward_risk_ratio=round(net_rr, 2),
            daily_loss_limit_usd=daily_loss_usd,
            drawdown_review_usd=drawdown_review_usd,
            warnings=warnings,
        )

    def check_correlated_exposure(
        self,
        open_positions: List[Dict[str, Any]],
        new_symbol: str,
        new_direction: str,
    ) -> Dict[str, Any]:
        """Analyzes correlation risk between EURUSD and GBPUSD (both USD-quoted).

        If both are Long EURUSD and Long GBPUSD, both represent short USD exposure.
        """
        usd_exposure_bias = 0  # +1 Long USD, -1 Short USD
        active_usd_risk = 0.0

        for pos in open_positions:
            sym = pos.get("symbol", "").upper()
            d = pos.get("direction", "").lower()
            risk = float(pos.get("risk_usd", 0.0))
            active_usd_risk += risk

            if sym in ("EURUSD", "GBPUSD"):
                # Long pair = Short USD
                usd_exposure_bias += (-1 if d == "long" else 1)

        # Proposed position
        new_sym = new_symbol.upper()
        new_dir = new_direction.lower()
        proposed_delta = (-1 if new_dir == "long" else 1) if new_sym in ("EURUSD", "GBPUSD") else 0

        total_bias = usd_exposure_bias + proposed_delta
        is_correlated_stack = abs(total_bias) >= 2

        return {
            "is_correlated_stack": is_correlated_stack,
            "net_usd_direction": "Neutral" if total_bias == 0 else ("Long USD" if total_bias > 0 else "Short USD"),
            "bias_score": total_bias,
            "warning": "Warning: Stacking correlated USD exposure across EURUSD and GBPUSD!" if is_correlated_stack else None,
        }
