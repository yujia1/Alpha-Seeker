"""Yahoo Finance helper endpoints to avoid CORS in the browser.

These endpoints fetch public chart data from Yahoo and normalize it to
our UnderlyingQuote shape for convenience.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple, List

import httpx
import yfinance as yf
from fastapi import APIRouter, HTTPException, Query

from ..models.market import UnderlyingQuote
import time
import math


router = APIRouter(prefix="/yahoo", tags=["yahoo"])

# simple in-process cache: symbol -> (expires_at, payload)
_cache: Dict[str, Tuple[float, UnderlyingQuote]] = {}
TTL_SECONDS = 30.0


async def _fetch_chart(symbol: str, range: str, interval: str) -> Dict[str, Any]:
    hosts: List[str] = ["query1.finance.yahoo.com", "query2.finance.yahoo.com"]
    intervals: List[str] = [interval, "5m", "15m"]
    last_exc: Optional[Exception] = None
    for host in hosts:
        for iv in intervals:
            url = f"https://{host}/v8/finance/chart/{symbol}"
            params = {"range": range, "interval": iv}
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    r = await client.get(url, params=params)
                    r.raise_for_status()
                    return r.json()
            except Exception as e:  # keep trying others
                last_exc = e
                continue
    if last_exc:
        raise last_exc


@router.get("/underlying", response_model=UnderlyingQuote)
async def yahoo_underlying(
    symbol: str = Query(..., min_length=1),
    range: str = Query("1d"),
    interval: str = Query("1m"),
    start: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end: Optional[str] = Query(None, description="YYYY-MM-DD"),
) -> UnderlyingQuote:
    # serve from cache if fresh
    now = time.time()
    key = f"{symbol}:{range}:{interval}:{start}:{end}"
    hit = _cache.get(key)
    if hit and hit[0] > now:
        return hit[1]

    # Prefer yfinance (server-side) to avoid client CORS and reduce 429s
    last: Optional[float] = None
    try:
        if start or end:
            df = yf.download(symbol, start=start, end=end, interval=interval, progress=False, prepost=True)
        else:
            df = yf.download(symbol, period=range, interval=interval, progress=False, prepost=True)
        if df is not None and not df.empty and "Close" in df.columns:
            closes = df["Close"].dropna()
            if not closes.empty:
                last = float(closes.iloc[-1])
    except Exception:
        last = None

    if last is None:
        # Fallback to Yahoo HTTP if yfinance fails
        try:
            data = await _fetch_chart(symbol, range, interval)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429 and hit:
                return hit[1]
            raise HTTPException(status_code=e.response.status_code, detail={
                "error": "YAHOO_ERROR",
                "detail": str(e),
            })
        except Exception as e:
            if hit:
                return hit[1]
            raise HTTPException(status_code=502, detail={
                "error": "YAHOO_ERROR",
                "detail": str(e),
            })

        result = (data or {}).get("chart", {}).get("result", [])
        if result:
            quote = (result[0] or {}).get("indicators", {}).get("quote", [])
            closes = (quote[0] or {}).get("close") if quote else None
            if isinstance(closes, list):
                for v in reversed(closes):
                    if v is not None:
                        try:
                            last = float(v)
                        except Exception:
                            last = None
                        break

    out = UnderlyingQuote(symbol=symbol.upper(), last=last, mid=last)
    _cache[key] = (now + TTL_SECONDS, out)
    return out


@router.get("/series")
async def yahoo_series(
    symbol: str = Query(..., min_length=1),
    range: str = Query("1mo"),
    interval: str = Query("1d"),
    start: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end: Optional[str] = Query(None, description="YYYY-MM-DD"),
) -> Dict[str, Any]:
    """Return series points for charting as [{t, o, h, l, c, v}]."""
    try:
        if start or end:
            df = yf.download(symbol, start=start, end=end, interval=interval, progress=False, prepost=True)
        else:
            df = yf.download(symbol, period=range, interval=interval, progress=False, prepost=True)
        points: List[Dict[str, Any]] = []
        if df is not None and not df.empty and "Close" in df.columns:
            for ts, row in df.iterrows():
                c = row.get("Close")
                if c is None:
                    continue
                ms = int(getattr(ts, 'timestamp')() * 1000)
                o = row.get("Open")
                h = row.get("High")
                l = row.get("Low")
                v = row.get("Volume")
                pt: Dict[str, Any] = {"t": ms, "c": float(c)}
                if o is not None: pt["o"] = float(o)
                if h is not None: pt["h"] = float(h)
                if l is not None: pt["l"] = float(l)
                if v is not None: pt["v"] = float(v)
                points.append(pt)
        return {"symbol": symbol.upper(), "points": points}
    except Exception as e:
        raise HTTPException(status_code=502, detail={
            "error": "YAHOO_ERROR",
            "detail": str(e),
        })


@router.get("/option-chain")
async def yahoo_option_chain(
    symbol: str = Query(..., min_length=1),
    expiry: str = Query(..., description="YYYY-MM-DD"),
    type: str = Query("calls", pattern="^(calls|puts)$"),
):
    """Return simplified option chain rows from Yahoo Finance using yfinance.
    Output schema aligns with our ChainItem: {strike, bid, ask, last, iv, oi, volume}.
    """
    try:
        tk = yf.Ticker(symbol)
        # validate expiry exists
        if tk.options and expiry not in tk.options:
            return {"results": [], "warnings": f"No options for {expiry}"}
        chain = tk.option_chain(expiry)
        df = chain.calls if type == "calls" else chain.puts
        rows = []
        # expected columns: strike, bid, ask, lastPrice, impliedVolatility, openInterest, volume
        for _, r in df.iterrows():
            def f(v):
                try:
                    if v is None:
                        return None
                    vv = float(v)
                    if math.isnan(vv) or math.isinf(vv):
                        return None
                    return vv
                except Exception:
                    return None
            rows.append({
                "strike": f(r.get("strike")),
                "bid": f(r.get("bid")),
                "ask": f(r.get("ask")),
                "last": f(r.get("lastPrice")),
                "iv": f(r.get("impliedVolatility")),
                "oi": f(r.get("openInterest")),
                "volume": f(r.get("volume")),
            })
        return {"results": rows}
    except Exception as e:
        raise HTTPException(status_code=502, detail={
            "error": "YAHOO_ERROR",
            "detail": str(e),
        })


@router.get("/expirations")
async def yahoo_expirations(symbol: str = Query(..., min_length=1)) -> Dict[str, Any]:
    """Return available option expiration dates (YYYY-MM-DD) for a ticker using yfinance."""
    try:
        tk = yf.Ticker(symbol)
        exps = tk.options or []
        return {"expirations": list(exps)}
    except Exception as e:
        raise HTTPException(status_code=502, detail={
            "error": "YAHOO_ERROR",
            "detail": str(e),
        })



