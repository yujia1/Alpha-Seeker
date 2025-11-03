"""Strategy comparison input/output models."""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class OptionLegInput(BaseModel):
    """One option leg in a strategy."""

    symbol: str
    expiry: str  # YYYY-MM-DD
    right: str = Field(..., pattern="^(C|P)$")
    strike: float = Field(..., gt=0)
    quantity: int = Field(1, gt=0, description="Number of contracts (positive)")
    side: str = Field("long", pattern="^(long|short)$")
    premium: Optional[float] = Field(
        default=None, description="Override premium; if omitted, use market mid"
    )


class StrategyAInput(BaseModel):
    """Single-leg strategy (e.g., long call/put)."""

    leg: OptionLegInput


class StrategyBInput(BaseModel):
    """Two-leg strategy (e.g., vertical spread)."""

    leg_long: OptionLegInput
    leg_short: OptionLegInput


class StrategyCInput(BaseModel):
    """Multi-leg strategy with optional underlying hedge (e.g., covered/hedged)."""

    legs: List[OptionLegInput]
    underlying_shares: int = Field(0, description="Positive for long, negative for short")


class PriceGrid(BaseModel):
    """Requested price grid parameters."""

    min: float
    max: float
    step: float = Field(1.0, gt=0)

    def build(self) -> List[float]:  # convenience (not used by pydantic)
        count = int(((self.max - self.min) / self.step)) + 1
        return [self.min + i * self.step for i in range(max(count, 0))]


class StrategyPnLPoint(BaseModel):
    """PnL at a specific price for all strategies."""

    price: float
    a: Optional[float] = None
    b: Optional[float] = None
    c: Optional[float] = None


class StrategySummary(BaseModel):
    """Summary metrics for a strategy across the grid."""

    breakeven: Optional[float] = None
    max_gain: Optional[float] = None
    max_loss: Optional[float] = None
    net_debit_credit: Optional[float] = None
    hedge_ratio: Optional[float] = None


class StrategyComparisonResponse(BaseModel):
    """Comparison result across a price grid for strategies A/B/C."""

    prices: List[float]
    pnl_a: Optional[List[float]] = None
    pnl_b: Optional[List[float]] = None
    pnl_c: Optional[List[float]] = None
    summary_a: Optional[StrategySummary] = None
    summary_b: Optional[StrategySummary] = None
    summary_c: Optional[StrategySummary] = None


