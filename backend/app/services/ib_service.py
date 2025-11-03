from __future__ import annotations

import os
import time
from typing import Optional

from ib_insync import IB, Stock, Option


class IBConn:
    _ib: Optional[IB] = None

    @classmethod
    def get(cls) -> IB:
        if cls._ib and cls._ib.isConnected():
            return cls._ib
        host = os.getenv("IB_HOST", "127.0.0.1")
        port = int(os.getenv("IB_PORT", "7497"))
        cid = int(os.getenv("IB_CLIENT_ID", "7"))
        ib = IB()
        for _ in range(5):
            try:
                ib.connect(host, port, clientId=cid, timeout=5)
                break
            except Exception:
                time.sleep(1)
        if not ib.isConnected():
            raise RuntimeError("IB connect failed. Start TWS/Gateway, enable API, check host/port.")
        ib.reqMarketDataType(1)
        cls._ib = ib
        return ib


def qualify_stock(symbol: str, exchange: str = "SMART", currency: str = "USD") -> Stock:
    ib = IBConn.get()
    c = Stock(symbol, exchange, currency)
    ib.qualifyContracts(c)
    return c


def qualify_option(symbol: str, expiry: str, strike: float, right: str, exchange: str = "SMART", currency: str = "USD") -> Option:
    ib = IBConn.get()
    c = Option(symbol, expiry, float(strike), right.upper(), exchange, currency)
    ib.qualifyContracts(c)
    return c


def mid_quote(tk) -> Optional[float]:
    bid, ask = getattr(tk, "bid", None), getattr(tk, "ask", None)
    if bid is None or ask is None or ask <= 0 or ask < bid:
        return None
    return 0.5 * (bid + ask)


