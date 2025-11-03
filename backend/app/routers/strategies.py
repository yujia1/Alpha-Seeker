"""Strategy comparison endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Response, HTTPException
import httpx
from pydantic import BaseModel, Field

from ..deps import get_ib_service
from ..ib_service import IBService
from ..services.data_provider import provider as data
from ..services.pricing import StrategyLeg, strategy_pnl, summarize, vectorized_underlying_pnl


router = APIRouter(prefix="/strategies", tags=["strategies"])


class StrategyABody(BaseModel):
    qtyLong: int = Field(..., gt=0)
    kHigh: float = Field(..., gt=0)
    qtyShort: int = Field(..., gt=0)
    kLow: float = Field(..., gt=0)
    premLong: Optional[float] = Field(default=None, ge=0)
    premShort: Optional[float] = Field(default=None, ge=0)


class StrategyBBody(BaseModel):
    qtyShort: int = Field(..., gt=0)
    kLow: float = Field(..., gt=0)
    qtyLong: int = Field(..., gt=0)
    kHigh: float = Field(..., gt=0)
    premShort: Optional[float] = Field(default=None, ge=0)
    premLong: Optional[float] = Field(default=None, ge=0)


class StrategyCBody(BaseModel):
    sharesShort: int = Field(..., gt=0)
    shortEntry: float = Field(..., gt=0)
    qtyCalls: int = Field(..., gt=0)
    kCall: float = Field(..., gt=0)
    premCall: Optional[float] = Field(default=None, ge=0)


class CompareBody(BaseModel):
    symbol: str
    exchange: str = "SMART"
    currency: str = "USD"
    expiry: str = Field(..., description="YYYYMMDD")
    priceMin: float
    priceMax: float
    priceStep: float = Field(1.0, gt=0)
    strategyA: Optional[StrategyABody] = None
    strategyB: Optional[StrategyBBody] = None
    strategyC: Optional[StrategyCBody] = None


def _iso_date(expiry_yyyymmdd: str) -> str:
    return f"{expiry_yyyymmdd[0:4]}-{expiry_yyyymmdd[4:6]}-{expiry_yyyymmdd[6:8]}"


async def _resolve_premium(ib: IBService, symbol: str, expiry_yyyymmdd: str, right: str, strike: float, override: Optional[float]) -> float:
    if override is not None:
        return float(override)
    if ib.settings.app_mock_mode:
        atm = 37.0
        d = abs(float(strike) - atm)
        return float(round(max(0.05, 0.6 + 0.04 * d + 0.001 * d * d), 2))
    q = await data.get_option_quote(symbol, expiry_yyyymmdd, strike, right)
    bid = q.get("bid")
    ask = q.get("ask")
    from ..ib_service import safe_mid
    mid = safe_mid(bid, ask)
    last = q.get("last")
    return float(mid or last or 0.0)


def _build_prices(min_p: float, max_p: float, step: float) -> List[float]:
    prices: List[float] = []
    v = min_p
    while v <= max_p + 1e-9:
        prices.append(round(v, 6))
        v += step
    return prices


@router.post("/compare")
async def compare(body: CompareBody, ib: IBService = Depends(get_ib_service), response: Response = None) -> Dict:
    symbol = body.symbol.upper()
    prices = _build_prices(body.priceMin, body.priceMax, body.priceStep)

    if ib.settings.app_mock_mode and response is not None:
        response.headers["X-Mock-Mode"] = "true"

    series: Dict[str, Optional[List[float]]] = {"A": None, "B": None, "C": None}
    summaries: Dict[str, Dict] = {}
    usedPremiums: Dict[str, Dict] = {}

    try:
        # Strategy A: long put spread (puts): long kHigh, short kLow
        if body.strategyA:
            prem_long = await _resolve_premium(ib, symbol, body.expiry, "P", body.strategyA.kHigh, body.strategyA.premLong)
            prem_short = await _resolve_premium(ib, symbol, body.expiry, "P", body.strategyA.kLow, body.strategyA.premShort)
            legs = [
                StrategyLeg(right="P", strike=body.strategyA.kHigh, quantity=body.strategyA.qtyLong, side="long", premium=prem_long),
                StrategyLeg(right="P", strike=body.strategyA.kLow, quantity=body.strategyA.qtyShort, side="short", premium=prem_short),
            ]
            pnl_a, net_a = strategy_pnl(prices, legs)
            series["A"] = pnl_a
            brk, mxg, mxl = summarize(prices, pnl_a)
            summary: Dict[str, Optional[float]] = {"breakeven": brk, "maxGain": mxg, "maxLoss": mxl}
            if net_a < 0:
                summary["netDebit"] = abs(net_a)
            elif net_a > 0:
                summary["netCredit"] = abs(net_a)
            summaries["A"] = summary
            usedPremiums["A"] = {"premLong": prem_long, "premShort": prem_short}

        # Strategy B: short kLow, long kHigh (calls)
        if body.strategyB:
            prem_short = await _resolve_premium(ib, symbol, body.expiry, "C", body.strategyB.kLow, body.strategyB.premShort)
            prem_long = await _resolve_premium(ib, symbol, body.expiry, "C", body.strategyB.kHigh, body.strategyB.premLong)
            legs = [
                StrategyLeg(right="C", strike=body.strategyB.kLow, quantity=body.strategyB.qtyShort, side="short", premium=prem_short),
                StrategyLeg(right="C", strike=body.strategyB.kHigh, quantity=body.strategyB.qtyLong, side="long", premium=prem_long),
            ]
            pnl_b, net_b = strategy_pnl(prices, legs)
            series["B"] = pnl_b
            brk, mxg, mxl = summarize(prices, pnl_b)
            summary: Dict[str, Optional[float]] = {"breakeven": brk, "maxGain": mxg, "maxLoss": mxl}
            if net_b < 0:
                summary["netDebit"] = abs(net_b)
            elif net_b > 0:
                summary["netCredit"] = abs(net_b)
            summaries["B"] = summary
            usedPremiums["B"] = {"premShort": prem_short, "premLong": prem_long}

        # Strategy C: short shares + long calls
        if body.strategyC:
            prem_call = await _resolve_premium(ib, symbol, body.expiry, "C", body.strategyC.kCall, body.strategyC.premCall)
            legs = [
                StrategyLeg(right="C", strike=body.strategyC.kCall, quantity=body.strategyC.qtyCalls, side="long", premium=prem_call)
            ]
            pnl_opts, net_opts = strategy_pnl(prices, legs)
            pnl_under = vectorized_underlying_pnl(prices, entry_price=body.strategyC.shortEntry, shares=-abs(body.strategyC.sharesShort))
            pnl_c = [o + u for o, u in zip(pnl_opts, pnl_under)]
            series["C"] = pnl_c
            brk, mxg, mxl = summarize(prices, pnl_c)
            hedge_ratio: Optional[float] = None
            if body.strategyC.qtyCalls > 0 and abs(body.strategyC.sharesShort) > 0:
                hedge_ratio = float(body.strategyC.qtyCalls * 100) / float(abs(body.strategyC.sharesShort))
            summaries["C"] = {"approxBreakeven": brk, "hedgeRatio": hedge_ratio}
            usedPremiums["C"] = {"premCall": prem_call}
    except httpx.HTTPStatusError as e:
        status = e.response.status_code
        if status == 429:
            raise HTTPException(status_code=429, detail={
                "error": "RATE_LIMIT",
                "detail": "Polygon rate limit reached",
                "guidance": "Use caching, slow down requests, or upgrade your plan.",
            })
        if status in (401, 403):
            raise HTTPException(status_code=status, detail={
                "error": "AUTH_ERROR",
                "detail": "Provider authentication failed",
                "guidance": "Verify provider credentials or TWS/Gateway setup and retry.",
            })
        raise HTTPException(status_code=422, detail={
            "error": "DATA_UNAVAILABLE_OR_INVALID",
            "detail": f"{e}",
            "guidance": "Verify provider connectivity and credentials, then retry.",
        })

    return {
        "prices": prices,
        "series": series,
        "summaries": summaries,
        "usedPremiums": usedPremiums,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mockMode": ib.settings.app_mock_mode,
        },
    }


