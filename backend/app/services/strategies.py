"""Strategy computation service combining market mids with pricing utilities."""

from __future__ import annotations

from typing import List, Optional, Tuple

from ..ib_service import IBService, safe_mid
from ..models.market import OptionContractIn
from ..models.strategies import (
    PriceGrid,
    StrategyAInput,
    StrategyBInput,
    StrategyCInput,
    StrategyComparisonResponse,
    StrategySummary,
)
from .pricing import StrategyLeg, strategy_pnl, summarize, vectorized_underlying_pnl


async def _resolve_premium(ib: IBService, contract: OptionContractIn, override: Optional[float]) -> float:
    """Return premium using override when provided, otherwise market mid (or 0)."""

    if override is not None:
        return float(override)
    quote = await ib.get_option_quote(contract)
    return float(quote.mid or quote.bid or 0.0)


def _build_prices(grid: PriceGrid) -> List[float]:
    prices: List[float] = []
    v = grid.min
    while v <= grid.max + 1e-9:  # include end
        prices.append(round(v, 6))
        v += grid.step
    return prices


async def compare_strategies(
    ib: IBService,
    grid: PriceGrid,
    a: Optional[StrategyAInput] = None,
    b: Optional[StrategyBInput] = None,
    c: Optional[StrategyCInput] = None,
) -> StrategyComparisonResponse:
    """Build price grid and compute PnL for strategies A/B/C.

    For each strategy, premiums are resolved from overrides when provided,
    otherwise the option mid-price is used.
    """

    prices = _build_prices(grid)

    pnl_a: Optional[List[float]] = None
    pnl_b: Optional[List[float]] = None
    pnl_c: Optional[List[float]] = None

    summary_a: Optional[StrategySummary] = None
    summary_b: Optional[StrategySummary] = None
    summary_c: Optional[StrategySummary] = None

    if a:
        prem = await _resolve_premium(
            ib,
            contract=OptionContractIn(
                symbol=a.leg.symbol,
                expiry=a.leg.expiry,
                right=a.leg.right,
                strike=a.leg.strike,
            ),
            override=a.leg.premium,
        )
        legs = [
            StrategyLeg(
                right=a.leg.right,
                strike=a.leg.strike,
                quantity=a.leg.quantity,
                side=a.leg.side,
                premium=prem,
            )
        ]
        pnl_a, net_a = strategy_pnl(prices, legs)
        brk, mxg, mxl = summarize(prices, pnl_a)
        summary_a = StrategySummary(
            breakeven=brk,
            max_gain=mxg,
            max_loss=mxl,
            net_debit_credit=net_a,
        )

    if b:
        prem_long = await _resolve_premium(
            ib,
            contract=OptionContractIn(
                symbol=b.leg_long.symbol,
                expiry=b.leg_long.expiry,
                right=b.leg_long.right,
                strike=b.leg_long.strike,
            ),
            override=b.leg_long.premium,
        )
        prem_short = await _resolve_premium(
            ib,
            contract=OptionContractIn(
                symbol=b.leg_short.symbol,
                expiry=b.leg_short.expiry,
                right=b.leg_short.right,
                strike=b.leg_short.strike,
            ),
            override=b.leg_short.premium,
        )
        legs = [
            StrategyLeg(
                right=b.leg_long.right,
                strike=b.leg_long.strike,
                quantity=b.leg_long.quantity,
                side=b.leg_long.side,
                premium=prem_long,
            ),
            StrategyLeg(
                right=b.leg_short.right,
                strike=b.leg_short.strike,
                quantity=b.leg_short.quantity,
                side=b.leg_short.side,
                premium=prem_short,
            ),
        ]
        pnl_b, net_b = strategy_pnl(prices, legs)
        brk, mxg, mxl = summarize(prices, pnl_b)
        summary_b = StrategySummary(
            breakeven=brk,
            max_gain=mxg,
            max_loss=mxl,
            net_debit_credit=net_b,
        )

    if c:
        legs: List[StrategyLeg] = []
        net_c: float = 0.0
        for leg in c.legs:
            prem = await _resolve_premium(
                ib,
                contract=OptionContractIn(
                    symbol=leg.symbol,
                    expiry=leg.expiry,
                    right=leg.right,
                    strike=leg.strike,
                ),
                override=leg.premium,
            )
            legs.append(
                StrategyLeg(
                    right=leg.right,
                    strike=leg.strike,
                    quantity=leg.quantity,
                    side=leg.side,
                    premium=prem,
                )
            )
        pnl_opts, net_opts = strategy_pnl(prices, legs)
        net_c += net_opts

        pnl_under: List[float] = []
        if c.underlying_shares:
            # Use first leg symbol for underlying entry price via mid
            first_symbol = c.legs[0].symbol
            ul = await ib.get_underlying_quote(first_symbol)
            entry = float(ul.mid or ul.last or ul.bid or ul.ask or 0.0)
            pnl_under = vectorized_underlying_pnl(prices, entry_price=entry, shares=c.underlying_shares)

        pnl_c = pnl_opts if not pnl_under else [po + pu for po, pu in zip(pnl_opts, pnl_under)]
        brk, mxg, mxl = summarize(prices, pnl_c)
        hedge_ratio = None
        total_contracts = sum(abs(leg.quantity) for leg in c.legs)
        if c.underlying_shares and total_contracts:
            hedge_ratio = c.underlying_shares / float(total_contracts * 100)
        summary_c = StrategySummary(
            breakeven=brk,
            max_gain=mxg,
            max_loss=mxl,
            net_debit_credit=net_c,
            hedge_ratio=hedge_ratio,
        )

    return StrategyComparisonResponse(
        prices=prices,
        pnl_a=pnl_a,
        pnl_b=pnl_b,
        pnl_c=pnl_c,
        summary_a=summary_a,
        summary_b=summary_b,
        summary_c=summary_c,
    )


