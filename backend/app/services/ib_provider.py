from __future__ import annotations

from typing import Any, Dict, List

from .ib_service import IBConn, qualify_stock, qualify_option, mid_quote


async def get_underlying(symbol: str, exchange: str = "SMART", currency: str = "USD") -> Dict[str, Any]:
    ib = IBConn.get()
    stk = qualify_stock(symbol, exchange, currency)
    tk = ib.reqMktData(stk, "", False, False)
    ib.sleep(0.4)
    last = tk.last if getattr(tk, "last", None) else getattr(tk, "close", None)
    return {
        "symbol": symbol.upper(),
        "last": last,
        "bid": getattr(tk, "bid", None),
        "ask": getattr(tk, "ask", None),
        "volume": getattr(tk, "volume", None),
    }


async def get_option_quote(symbol: str, expiry: str, strike: float, right: str, exchange: str = "SMART", currency: str = "USD") -> Dict[str, Any]:
    ib = IBConn.get()
    opt = qualify_option(symbol, expiry, strike, right, exchange, currency)
    tk = ib.reqMktData(opt, "100,106", False, False)
    ib.sleep(0.6)
    g = getattr(tk, "modelGreeks", None)
    return {
        "symbol": symbol.upper(),
        "expiry": expiry,
        "strike": strike,
        "right": right.upper(),
        "bid": getattr(tk, "bid", None),
        "ask": getattr(tk, "ask", None),
        "last": getattr(tk, "last", None),
        "iv": getattr(g, "impliedVol", None) if g else None,
        "delta": getattr(g, "delta", None) if g else None,
        "gamma": getattr(g, "gamma", None) if g else None,
        "theta": getattr(g, "theta", None) if g else None,
        "vega": getattr(g, "vega", None) if g else None,
    }


async def get_option_mids(symbol: str, expiry: str, right: str, strikes: List[float], exchange: str = "SMART", currency: str = "USD") -> List[Dict[str, Any]]:
    ib = IBConn.get()
    out: List[Dict[str, Any]] = []
    for k in strikes:
        opt = qualify_option(symbol, expiry, k, right, exchange, currency)
        tk = ib.reqMktData(opt, "", False, False)
        ib.sleep(0.25)
        out.append(
            {
                "strike": float(k),
                "bid": getattr(tk, "bid", None),
                "ask": getattr(tk, "ask", None),
                "last": getattr(tk, "last", None),
                "mid": mid_quote(tk),
                "oi": getattr(tk, "optOpenInterest", None),
                "volume": getattr(tk, "volume", None),
            }
        )
    return out


