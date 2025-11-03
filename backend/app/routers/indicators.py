"""Technical indicators endpoints (Polygon only)."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query

from ..config import get_settings
from ..services import polygon_service as poly


router = APIRouter(prefix="/indicators", tags=["indicators"])


def _ensure_polygon():
    ds = os.getenv("DATA_SOURCE", "ib").lower()
    if ds != "polygon":
        raise HTTPException(status_code=501, detail={
            "error": "NOT_IMPLEMENTED",
            "detail": "Indicators are available with Polygon provider only.",
        })


def _ok(data: Dict[str, Any]) -> Dict[str, Any]:
    # Normalize to { values: [{t, v}], underlying?: {...} }
    vals = []
    for v in (data.get("results", {}).get("values") or []):
        t = v.get("timestamp") or v.get("timestamp_ms") or v.get("t")
        vals.append({"t": t, "v": v.get("value")})
    res: Dict[str, Any] = {"values": vals}
    if data.get("results", {}).get("underlying"):
        res["underlying"] = data["results"]["underlying"]
    return res


@router.get("/sma")
async def sma(optionsTicker: str, window: int = 50, timespan: str = Query("day"), limit: int = 100, order: str = "desc") -> Dict[str, Any]:
    _ensure_polygon()
    data = await poly.indicator_sma(optionsTicker, window=window, timespan=timespan, limit=limit, order=order)
    return _ok(data)


@router.get("/ema")
async def ema(optionsTicker: str, window: int = 50, timespan: str = Query("day"), limit: int = 100, order: str = "desc") -> Dict[str, Any]:
    _ensure_polygon()
    data = await poly.indicator_ema(optionsTicker, window=window, timespan=timespan, limit=limit, order=order)
    return _ok(data)


@router.get("/macd")
async def macd(optionsTicker: str, short_window: int = 12, long_window: int = 26, signal_window: int = 9, timespan: str = Query("day"), limit: int = 100, order: str = "desc") -> Dict[str, Any]:
    _ensure_polygon()
    data = await poly.indicator_macd(optionsTicker, short_window=short_window, long_window=long_window, signal_window=signal_window, timespan=timespan, limit=limit, order=order)
    # MACD returns values with multiple keys; pass through
    return {"values": data.get("results", {}).get("values", [])}


@router.get("/rsi")
async def rsi(optionsTicker: str, window: int = 14, timespan: str = Query("day"), limit: int = 100, order: str = "desc") -> Dict[str, Any]:
    _ensure_polygon()
    data = await poly.indicator_rsi(optionsTicker, window=window, timespan=timespan, limit=limit, order=order)
    return _ok(data)


