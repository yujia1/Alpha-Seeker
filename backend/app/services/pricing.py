"""Pricing utilities and vectorized PnL calculations.

Implements intrinsic value functions, contract multiplier handling, and
grid-based PnL calculations for three generic strategy shapes (A/B/C).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple
import numpy as np


CONTRACT_MULTIPLIER = 100.0


def call_intrinsic(underlying_price: float, strike: float) -> float:
    """Intrinsic value of a call at expiration."""

    return max(0.0, underlying_price - strike)


def put_intrinsic(underlying_price: float, strike: float) -> float:
    """Intrinsic value of a put at expiration."""

    return max(0.0, strike - underlying_price)


def option_intrinsic(right: str, underlying_price: float, strike: float) -> float:
    """Intrinsic for C/P option at expiration."""

    return call_intrinsic(underlying_price, strike) if right == "C" else put_intrinsic(underlying_price, strike)


def vectorized_leg_pnl(
    prices: Iterable[float],
    right: str,
    strike: float,
    quantity: int,
    side: str,
    premium: float,
) -> List[float]:
    """Vectorized per-price PnL for a single option leg at expiration.

    Parameters
    ----------
    prices: Iterable[float]
        Underlying prices across the grid.
    right: str
        'C' for call, 'P' for put.
    strike: float
        Strike price of the option.
    quantity: int
        Number of contracts (positive integer).
    side: str
        'long' or 'short'.
    premium: float
        Paid (debit) for long; received (credit) for short. Always non-negative.
    """

    sign = 1.0 if side == "long" else -1.0
    qty = float(quantity)
    px = np.asarray(list(prices), dtype=float)
    if right == "C":
        intrinsic = np.maximum(0.0, px - float(strike))
    else:
        intrinsic = np.maximum(0.0, float(strike) - px)
    payoff = intrinsic - float(premium)
    pnl = sign * qty * CONTRACT_MULTIPLIER * payoff
    return pnl.tolist()


def vectorized_underlying_pnl(prices: Iterable[float], entry_price: float, shares: int) -> List[float]:
    """Underlying PnL for a static share position at expiration (linear)."""

    px = np.asarray(list(prices), dtype=float)
    pnl = (px - float(entry_price)) * float(shares)
    return pnl.tolist()


def series_add(*series: Iterable[float]) -> List[float]:
    """Element-wise sum of same-length series."""

    arrays = [np.asarray(list(s), dtype=float) for s in series if s is not None]
    if not arrays:
        return []
    total = np.sum(arrays, axis=0)
    return total.tolist()


def net_debit_credit(leg_sign: str, quantity: int, premium: float) -> float:
    """Signed premium impact in dollars for a leg (positive=credit, negative=debit)."""

    sign = 1.0 if leg_sign == "short" else -1.0
    return sign * float(quantity) * CONTRACT_MULTIPLIER * premium


def summarize(prices: List[float], pnl: List[float]) -> Tuple[Optional[float], float, float]:
    """Compute breakeven (closest to 0), max gain, and max loss over the grid."""

    if not prices or not pnl:
        return None, 0.0, 0.0
    px = np.asarray(prices, dtype=float)
    y = np.asarray(pnl, dtype=float)
    max_gain = float(np.max(y))
    max_loss = float(np.min(y))

    # Find indices where sign changes to interpolate; fallback to closest-to-zero
    signs = np.sign(y)
    zero_cross = np.where(signs[:-1] * signs[1:] < 0)[0]
    breakeven: Optional[float] = None
    if zero_cross.size > 0:
        i = int(zero_cross[0])
        x0, x1 = px[i], px[i + 1]
        y0, y1 = y[i], y[i + 1]
        if y1 != y0:
            breakeven = float(x0 + (0 - y0) * (x1 - x0) / (y1 - y0))
        else:
            breakeven = float(x0)
    else:
        breakeven = float(px[np.argmin(np.abs(y))])
    return breakeven, max_gain, max_loss


@dataclass
class StrategyLeg:
    right: str  # 'C' or 'P'
    strike: float
    quantity: int
    side: str  # 'long' or 'short'
    premium: float


def strategy_pnl(prices: List[float], legs: List[StrategyLeg]) -> Tuple[List[float], float]:
    """Compute total PnL series and net debit/credit for a set of option legs."""

    series: List[List[float]] = []
    net: float = 0.0
    for leg in legs:
        series.append(
            vectorized_leg_pnl(
                prices,
                right=leg.right,
                strike=leg.strike,
                quantity=leg.quantity,
                side=leg.side,
                premium=leg.premium,
            )
        )
        net += net_debit_credit(leg.side, leg.quantity, leg.premium)
    return series_add(*series), net


