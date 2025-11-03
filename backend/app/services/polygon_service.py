"""Polygon.io REST helpers for market data.

These functions are used in live mode. Mock mode is handled at router level.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple

import httpx
import json
import time
from redis.asyncio import Redis
from ..config import get_settings

BASE_URL = "https://api.polygon.io"

_redis: Optional[Redis] = None
_memory_cache: Dict[str, Tuple[float, str]] = {}


def _cache_key(prefix: str, *parts: Any) -> str:
    return prefix + ":" + ":".join(str(p) for p in parts)


async def _get_redis() -> Optional[Redis]:
    global _redis
    if _redis is not None:
        return _redis
    settings = get_settings()
    url = settings.polygon_redis_url
    if not url:
        return None
    _redis = Redis.from_url(url)
    return _redis


async def _cache_get(key: str) -> Optional[Dict[str, Any]]:
    r = await _get_redis()
    if r:
        raw = await r.get(key)
        if raw:
            return json.loads(raw)
        return None
    # memory fallback
    now = time.time()
    entry = _memory_cache.get(key)
    if not entry:
        return None
    expires_at, raw = entry
    if now > expires_at:
        _memory_cache.pop(key, None)
        return None
    return json.loads(raw)


async def _cache_set(key: str, value: Dict[str, Any], ttl: int) -> None:
    r = await _get_redis()
    raw = json.dumps(value)
    if r:
        await r.set(key, raw, ex=ttl)
        return
    _memory_cache[key] = (time.time() + ttl, raw)


def _api_key() -> str:
    settings = get_settings()
    # Prefer settings (reads .env) and fall back to process env
    return (settings.polygon_api_key or os.getenv("POLYGON_API_KEY", "") or "")


def _auth_params() -> Dict[str, str]:
    key = _api_key()
    if not key:
        return {}
    return {"apiKey": key}


def _headers() -> Dict[str, str]:
    key = _api_key()
    if not key:
        return {}
    # Provide both common auth styles to maximize compatibility
    return {
        "Authorization": f"Bearer {key}",
        "X-Polygon-API-Key": key,
    }


async def get_underlying_snapshot(symbol: str) -> Dict[str, Any]:
    key = _cache_key("ul_snap", symbol.upper())
    cached = await _cache_get(key)
    if cached:
        return cached
    url = f"{BASE_URL}/v2/snapshot/locale/us/markets/stocks/tickers/{symbol.upper()}"
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=_auth_params(), headers=_headers())
        r.raise_for_status()
        data = r.json()
    await _cache_set(key, data, ttl=2)
    return data


def build_option_symbol(symbol: str, expiry_yyyymmdd: str, right: str, strike: float) -> str:
    # OCC style with Polygon prefix: O: + TICKER + YYMMDD + C/P + 8-digit strike (price * 1000)
    e = expiry_yyyymmdd.replace("-", "")
    yymmdd = f"{e[2:4]}{e[4:6]}{e[6:8]}"
    strike_int = int(round(float(strike) * 1000))
    strike_str = f"{strike_int:08d}"
    return f"O:{symbol.upper()}{yymmdd}{right.upper()}{strike_str}"


async def get_option_snapshot(underlying: str, option_ticker: str) -> Dict[str, Any]:
    key = _cache_key("opt_snap", option_ticker)
    cached = await _cache_get(key)
    if cached:
        return cached
    url = f"{BASE_URL}/v3/snapshot/options/{underlying.upper()}/{option_ticker}"
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=_auth_params(), headers=_headers())
        r.raise_for_status()
        data = r.json()
    await _cache_set(key, data, ttl=2)
    return data


async def get_option_chain(symbol: str, expiry: Optional[str] = None) -> List[Dict[str, Any]]:
    key = _cache_key("opt_chain", symbol.upper(), expiry or "-")
    cached = await _cache_get(key)
    if cached:
        return cached.get("results", [])
    params = {"underlying_ticker": symbol.upper(), "limit": "1000"}
    if expiry:
        params["expiration_date"] = expiry
    params.update(_auth_params())
    url = f"{BASE_URL}/v3/reference/options/contracts"
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params, headers=_headers())
        r.raise_for_status()
        data = r.json()
    await _cache_set(key, data, ttl=60)
    return data.get("results", []) or []


async def get_option_chain_snapshot(
    symbol: str,
    *,
    expiration_date: Optional[str] = None,
    contract_type: Optional[str] = None,
    strike_price: Optional[float] = None,
    limit: int = 250,
) -> Dict[str, Any]:
    """Call Polygon chain snapshot endpoint.

    Maps to GET /v3/snapshot/options/{underlyingAsset}
    Supports optional filters and returns raw JSON (caller maps fields).
    """

    params: Dict[str, Any] = _auth_params()
    params.update({"limit": str(limit)})
    if expiration_date:
        params["expiration_date"] = expiration_date
    if contract_type:
        params["contract_type"] = contract_type
    if strike_price is not None:
        params["strike_price"] = strike_price
    url = f"{BASE_URL}/v3/snapshot/options/{symbol.upper()}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=params, headers=_headers())
        r.raise_for_status()
        return r.json()


# -------- Technical Indicators (options) ---------

async def _indicator_get(path: str, options_ticker: str, params: Dict[str, Any]) -> Dict[str, Any]:
    p = _auth_params()
    p.update(params)
    url = f"{BASE_URL}{path}/{options_ticker}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=p, headers=_headers())
        r.raise_for_status()
        return r.json()


async def indicator_sma(options_ticker: str, **params: Any) -> Dict[str, Any]:
    return await _indicator_get("/v1/indicators/sma", options_ticker, params)


async def indicator_ema(options_ticker: str, **params: Any) -> Dict[str, Any]:
    return await _indicator_get("/v1/indicators/ema", options_ticker, params)


async def indicator_macd(options_ticker: str, **params: Any) -> Dict[str, Any]:
    return await _indicator_get("/v1/indicators/macd", options_ticker, params)


async def indicator_rsi(options_ticker: str, **params: Any) -> Dict[str, Any]:
    return await _indicator_get("/v1/indicators/rsi", options_ticker, params)


