"""Market data endpoints using the IB service."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, HTTPException
import httpx

from ..deps import get_ib_service
from ..ib_service import IBService, safe_mid
from ..services.data_provider import provider as data
from ..services import polygon_service as polygon
from ..services.ib_service import IBConn
from ..config import get_settings
from ..models.market import OptionChainItem, OptionQuote, UnderlyingQuote


# Public router for top-level health endpoint
public_router = APIRouter(tags=["market"])


@public_router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@public_router.get("/health/polygon")
async def health_polygon() -> dict:
    settings = get_settings()
    if settings.app_mock_mode:
        return {"connected": False, "auth": None, "mockMode": True}
    try:
        # Light snapshot to validate connectivity and API key
        await polygon.get_underlying_snapshot("AAPL")
        return {"connected": True, "auth": True}
    except httpx.HTTPStatusError as e:
        status = e.response.status_code
        if status in (401, 403):
            return {"connected": True, "auth": False}
        if status == 429:
            return {"connected": True, "auth": True, "rateLimited": True}
        return {"connected": False, "auth": None, "error": str(e)}
    except Exception as e:
        return {"connected": False, "auth": None, "error": str(e)}

# Polygon health removed in IB-first configuration


# Market endpoints under /market
router = APIRouter(prefix="/market", tags=["market"])
@public_router.get("/health/ib")
def health_ib() -> dict:
    import os
    host = os.getenv("IB_HOST", "127.0.0.1")
    port = int(os.getenv("IB_PORT", "7497"))
    cid = int(os.getenv("IB_CLIENT_ID", "7"))
    try:
        ok = IBConn.get().isConnected()
    except Exception:
        ok = False
    return {"connected": ok, "host": host, "port": port, "clientId": cid}



@router.get("/underlying", response_model=UnderlyingQuote)
async def get_underlying(
    symbol: str = Query(..., description="Underlying symbol, e.g. AAPL"),
    exchange: str = Query("SMART"),
    currency: str = Query("USD"),
    ib: IBService = Depends(get_ib_service),
    response: Response = None,  # type: ignore[assignment]
) -> UnderlyingQuote:
    """Return underlying quote including bid/ask/last/close and mid."""

    # Mock mode handled by service helper
    if ib.settings.app_mock_mode:
        if response is not None:
            response.headers["X-Mock-Mode"] = "true"
        q = await ib.get_underlying_quote(symbol)
        return UnderlyingQuote(
            symbol=q.symbol,
            bid=q.bid,
            ask=q.ask,
            last=q.last,
            close=q.last,
            mid=q.mid,
            iv=None,
        )

    # Live mode via selected provider
    try:
        u = await data.get_underlying(symbol, exchange, currency)
        bid = u.get("bid")
        ask = u.get("ask")
        last = u.get("last")
        mid = safe_mid(bid, ask) or last
        if mid is None and last is None:
            raise RuntimeError("Invalid mid/last price from provider")
        return UnderlyingQuote(
            symbol=symbol.upper(),
            bid=bid,
            ask=ask,
            last=last,
            close=last,
            mid=mid,
            iv=None,
        )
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
    except Exception as e:
        raise HTTPException(status_code=422, detail={
            "error": "DATA_UNAVAILABLE_OR_INVALID",
            "detail": f"{e}",
            "guidance": "Verify provider connectivity and credentials, then retry.",
        })


@router.get("/option-quote", response_model=OptionQuote)
async def get_option_quote(
    symbol: str = Query(...),
    expiry: str = Query(..., description="YYYYMMDD"),
    strike: float = Query(...),
    right: str = Query(..., pattern="^(C|P)$"),
    exchange: str = Query("SMART"),
    currency: str = Query("USD"),
    ib: IBService = Depends(get_ib_service),
    response: Response = None,  # type: ignore[assignment]
) -> OptionQuote:
    """Return an option quote with greeks when available from modelGreeks."""

    if ib.settings.app_mock_mode:
        if response is not None:
            response.headers["X-Mock-Mode"] = "true"
        # synthesize around 100 ATM
        last = 37.0
        # Smile handled by service when using service directly; keep simple here
        d = abs(strike - last)
        mid = round(max(0.05, 0.6 + 0.04 * d + 0.001 * d * d), 2)
        return OptionQuote(
            symbol=symbol.upper(),
            expiry=expiry,
            right=right,
            strike=strike,
            bid=mid - 0.05,
            ask=mid + 0.05,
            last=mid,
            mid=mid,
            iv=0.9,
        )

    try:
        q = await data.get_option_quote(symbol, expiry, strike, right, exchange, currency)
        bid = q.get("bid")
        ask = q.get("ask")
        last = q.get("last")
        mid = safe_mid(bid, ask) or last
        return OptionQuote(
            symbol=symbol.upper(),
            expiry=expiry,
            right=right,
            strike=strike,
            bid=bid,
            ask=ask,
            last=last,
            mid=mid,
            iv=q.get("iv"),
            delta=q.get("delta"),
            gamma=q.get("gamma"),
            theta=q.get("theta"),
            vega=q.get("vega"),
        )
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
    except Exception as e:
        raise HTTPException(status_code=422, detail={
            "error": "DATA_UNAVAILABLE_OR_INVALID",
            "detail": f"{e}",
            "guidance": "Verify provider connectivity and credentials, then retry.",
        })


@router.get("/chain", response_model=List[OptionChainItem])
async def get_chain(
    symbol: str = Query(...),
    expiry: str = Query(..., description="YYYYMMDD"),
    right: str = Query(..., pattern="^(C|P)$"),
    strikesCsv: Optional[str] = Query(None),
    exchange: str = Query("SMART"),
    currency: str = Query("USD"),
    ib: IBService = Depends(get_ib_service),
    response: Response = None,  # type: ignore[assignment]
) -> List[OptionChainItem]:
    """Return a simplified option chain for given expiry and right.

    If strikesCsv is omitted, fetch available strikes and select ~25 near ATM.
    """

    if ib.settings.app_mock_mode:
        if response is not None:
            response.headers["X-Mock-Mode"] = "true"
        # build synthetic strikes around 100
        atm = 37.0
        strikes = [round(atm + (i - 12) * 1.0, 2) for i in range(25)] if not strikesCsv else [float(s) for s in strikesCsv.split(",")]
        items: List[OptionChainItem] = []
        for k in strikes:
            d = abs(atm - k)
            mid = round(max(0.05, 0.6 + 0.04 * d + 0.001 * d * d), 2)
            items.append(OptionChainItem(strike=k, bid=round(mid - 0.05, 2), ask=round(mid + 0.05, 2), last=round(mid, 2), iv=0.9, oi=100, volume=0))
        return items

    if strikesCsv:
        strikes = [float(s) for s in strikesCsv.split(",") if s.strip()]
    else:
        # Determine ATM from provider underlying and build ~25 strikes around ATM
        try:
            u = await data.get_underlying(symbol, exchange, currency)
            last = u.get("last")
        except Exception:
            last = None
        if last:
            center = float(last)
            strikes = [round(center + (i - 12) * 1.0, 2) for i in range(25)]
        else:
            strikes = []

    try:
        mids = await data.get_option_mids(symbol, expiry, right, strikes, exchange, currency)
        return [
            OptionChainItem(
                strike=float(m["strike"]),
                bid=m.get("bid"),
                ask=m.get("ask"),
                last=m.get("last"),
                iv=m.get("iv"),
                oi=m.get("oi"),
                volume=m.get("volume"),
            )
            for m in mids
        ]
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
    except Exception as e:
        raise HTTPException(status_code=422, detail={
            "error": "DATA_UNAVAILABLE_OR_INVALID",
            "detail": f"{e}",
            "guidance": "Verify provider connectivity and credentials, then retry.",
        })


