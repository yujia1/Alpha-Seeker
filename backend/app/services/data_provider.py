"""Unified data provider facade selecting IB or Polygon by DATA_SOURCE."""

from __future__ import annotations

import os
from typing import Any, Dict, List

ds = os.getenv("DATA_SOURCE", "ib").lower()

if ds == "ib":
    from . import ib_provider as provider  # type: ignore
elif ds == "polygon":
    # Wrap polygon_service to a provider-compatible interface
    from . import polygon_service as _poly  # type: ignore
    from ..ib_service import safe_mid  # reuse robust mid helper

    class _PolygonProvider:
        @staticmethod
        async def get_underlying(symbol: str, exchange: str = "SMART", currency: str = "USD") -> Dict[str, Any]:
            snap = await _poly.get_underlying_snapshot(symbol)
            t = snap.get("ticker", {})
            lt = t.get("lastTrade", {})
            lq = t.get("lastQuote", {})
            day = t.get("day", {})
            bid = lq.get("p")
            ask = lq.get("P")
            mid = safe_mid(bid, ask)
            last = lt.get("p") or mid
            return {"symbol": symbol.upper(), "last": last, "bid": bid, "ask": ask, "volume": t.get("day", {}).get("v")}

        @staticmethod
        async def get_option_quote(symbol: str, expiry: str, strike: float, right: str, exchange: str = "SMART", currency: str = "USD") -> Dict[str, Any]:
            opt_symbol = _poly.build_option_symbol(symbol, expiry, right, strike)
            snap = await _poly.get_option_snapshot(symbol, opt_symbol)
            res = snap.get("results", [{}])[0] if isinstance(snap.get("results"), list) else snap.get("results", {})
            q = res.get("last_quote", {})
            bid = (q.get("bid") or {}).get("price")
            ask = (q.get("ask") or {}).get("price")
            lt = res.get("last_trade", {})
            greeks = res.get("greeks", {})
            return {
                "symbol": symbol.upper(),
                "expiry": expiry,
                "strike": strike,
                "right": right.upper(),
                "bid": bid,
                "ask": ask,
                "last": lt.get("price"),
                "iv": greeks.get("iv"),
                "delta": greeks.get("delta"),
                "gamma": greeks.get("gamma"),
                "theta": greeks.get("theta"),
                "vega": greeks.get("vega"),
            }

        @staticmethod
        async def get_option_mids(symbol: str, expiry: str, right: str, strikes: List[float], exchange: str = "SMART", currency: str = "USD") -> List[Dict[str, Any]]:
            # Prefer chain snapshot to minimize rate limits; fallback to per-contract snapshot
            try:
                ct = {"C": "call", "P": "put"}.get(right.upper())
                snap = await _poly.get_option_chain_snapshot(symbol, expiration_date=f"{expiry[:4]}-{expiry[4:6]}-{expiry[6:8]}", contract_type=ct)
                results = snap.get("results", []) or []
                # If specific strikes requested, filter
                want = set(float(k) for k in strikes) if strikes else None
                out: List[Dict[str, Any]] = []
                for res in results:
                    k = float(res.get("details", {}).get("strike_price") or res.get("strike_price") or 0)
                    if want is not None and k not in want:
                        continue
                    q = res.get("last_quote", {})
                    bid = (q.get("bid") or {}).get("price")
                    ask = (q.get("ask") or {}).get("price")
                    out.append({
                        "strike": k,
                        "bid": bid,
                        "ask": ask,
                        "last": (res.get("last_trade") or {}).get("price"),
                        "mid": safe_mid(bid, ask),
                        "iv": res.get("implied_volatility"),
                        "oi": res.get("open_interest"),
                        "volume": res.get("day", {}).get("volume") or res.get("volume"),
                    })
                if out:
                    return out
            except Exception:
                pass
            # Fallback: per-strike snapshots
            out: List[Dict[str, Any]] = []
            for k in strikes:
                opt_symbol = _poly.build_option_symbol(symbol, expiry, right, float(k))
                snap = await _poly.get_option_snapshot(symbol, opt_symbol)
                res = snap.get("results", [{}])[0] if isinstance(snap.get("results"), list) else snap.get("results", {})
                q = res.get("last_quote", {})
                bid = (q.get("bid") or {}).get("price")
                ask = (q.get("ask") or {}).get("price")
                lt = res.get("last_trade", {})
                out.append({
                    "strike": float(k),
                    "bid": bid,
                    "ask": ask,
                    "last": lt.get("price"),
                    "mid": safe_mid(bid, ask),
                    "iv": res.get("implied_volatility"),
                    "oi": res.get("open_interest"),
                    "volume": res.get("volume"),
                })
            return out

    provider = _PolygonProvider()  # type: ignore
else:
    raise RuntimeError(f"Unknown DATA_SOURCE={ds}")


