"""Transaction Cost Modeling for Forex Research.

Provides realistic simulation of:
- Fixed or variable spread (in pips)
- Commission (e.g. $6.00 / lot round turn)
- Execution slippage (in pips)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class CostBreakdown:
    """Detailed itemization of transaction costs for a trade."""
    spread_pips: float
    slippage_pips: float
    total_cost_pips: float
    cost_in_r: float
    commission_usd: float
    spread_cost_usd: float
    total_cost_usd: float


class CostModel:
    """Calculates all trading friction costs and converts them to R-multiples and USD."""

    def __init__(
        self,
        pip_size: float = 0.0001,
        default_spread_pips: float = 1.0,
        slippage_pips: float = 0.2,
        commission_per_lot_usd: float = 6.0,  # Round turn ($3.00/side)
        lot_size_units: float = 100000.0,
    ) -> None:
        self.pip_size = pip_size
        self.default_spread_pips = default_spread_pips
        self.slippage_pips = slippage_pips
        self.commission_per_lot_usd = commission_per_lot_usd
        self.lot_size_units = lot_size_units

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> CostModel:
        """Constructs CostModel from configuration dictionary."""
        costs_cfg = config.get("costs", {})
        strat_cfg = config.get("strategy", {})
        pip_size = float(strat_cfg.get("pip_size", config.get("pip_size", 0.0001)))
        round_trip_pips = float(costs_cfg.get("round_trip_cost_pips", config.get("round_trip_cost_pips", 1.2)))
        commission = float(costs_cfg.get("commission_per_lot_usd", 6.0))
        slippage = float(costs_cfg.get("slippage_pips", 0.2))

        return cls(
            pip_size=pip_size,
            default_spread_pips=round_trip_pips,
            slippage_pips=slippage,
            commission_per_lot_usd=commission,
        )

    def calculate_trade_costs(
        self,
        risk_price: float,
        position_lots: float = 1.0,
        historical_spread_pips: Optional[float] = None,
    ) -> CostBreakdown:
        """Computes cost breakdown given price risk and lot size."""
        spread = historical_spread_pips if historical_spread_pips is not None else self.default_spread_pips
        total_pips = spread + self.slippage_pips

        cost_price = total_pips * self.pip_size
        cost_in_r = cost_price / risk_price if risk_price > 0 else 0.0

        # USD cost calculations (for USD quoted pairs: EURUSD, GBPUSD, 1 pip / lot = $10)
        pip_value_usd = self.lot_size_units * self.pip_size * position_lots
        spread_usd = spread * pip_value_usd
        slippage_usd = self.slippage_pips * pip_value_usd
        comm_usd = self.commission_per_lot_usd * position_lots
        total_usd = spread_usd + slippage_usd + comm_usd

        return CostBreakdown(
            spread_pips=round(spread, 2),
            slippage_pips=round(self.slippage_pips, 2),
            total_cost_pips=round(total_pips, 2),
            cost_in_r=round(cost_in_r, 4),
            commission_usd=round(comm_usd, 2),
            spread_cost_usd=round(spread_usd, 2),
            total_cost_usd=round(total_usd, 2),
        )
