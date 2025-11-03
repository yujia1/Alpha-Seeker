"""Interactive Brokers service and robust quote helpers.

This module encapsulates connection management to IB via `ib_insync` and
provides quote retrieval with throttling and a robust mid-price helper.

When `APP_MOCK_MODE=true` the service returns canned data without
touching the network to support local development and testing.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from .config import Settings
from .models.market import OptionContractIn, OptionQuote, UnderlyingQuote


try:  # Import lazily to allow mock mode without dependency at runtime
    from ib_insync import IB, Option, Stock
except Exception:  # pragma: no cover - allows tests to run without ib_insync
    IB = None  # type: ignore[assignment]
    Option = None  # type: ignore[assignment]
    Stock = None  # type: ignore[assignment]


def safe_mid(bid: Optional[float], ask: Optional[float]) -> Optional[float]:
    """Compute a robust mid-price.

    Returns None when quotes are missing, non-positive, or inverted (ask < bid).
    """

    if bid is None or ask is None:
        return None
    if bid <= 0 or ask <= 0:
        return None
    if ask < bid:
        return None
    return (bid + ask) / 2.0


@dataclass
class IBService:
    """Service wrapper for IB connection and market data access.

    The connection is established lazily on first use. All public methods
    are asyncio-compatible and throttle outbound requests to avoid hitting
    rate limits.
    """

    settings: Settings
    _ib: Optional["IB"] = None
    _lock: asyncio.Lock = asyncio.Lock()

    async def _ensure_connected(self) -> None:
        """Ensure there is an active IB connection unless in mock mode."""

        if self.settings.app_mock_mode:
            return

        if IB is None:  # pragma: no cover - defensive guard for missing dep
            raise RuntimeError("ib_insync is not available")

        if self._ib and getattr(self._ib, "isConnected", lambda: False)():
            return

        async with self._lock:
            if self._ib and getattr(self._ib, "isConnected", lambda: False)():
                return
            self._ib = IB()
            # Prefer async connect to integrate with FastAPI's event loop
            await self._ib.connectAsync(
                host=self.settings.ib_host,
                port=self.settings.ib_port,
                clientId=self.settings.ib_client_id,
            )

    async def _throttle(self) -> None:
        """Throttle requests to be gentle with IB rate limits."""

        await asyncio.sleep(0.2)

    def is_connected(self) -> bool:
        """Return current connection status without attempting to connect."""

        if self.settings.app_mock_mode:
            return False
        if IB is None or self._ib is None:
            return False
        try:
            return bool(self._ib.isConnected())
        except Exception:
            return False

    async def get_underlying_quote(self, symbol: str) -> UnderlyingQuote:
        """Fetch a robust underlying quote for the given symbol."""

        if self.settings.app_mock_mode or IB is None:
            # Deterministic canned data for tests and offline dev
            last = 37.0
            return UnderlyingQuote(
                symbol=symbol.upper(),
                bid=last - 0.1,
                ask=last + 0.1,
                last=last,
                close=last,
                mid=last,
                iv=0.9,
            )

        await self._ensure_connected()
        assert self._ib is not None

        contract = Stock(symbol.upper(), exchange="SMART", currency="USD")
        self._ib.qualifyContracts(contract)
        tickers = await self._ib.reqTickersAsync(contract)
        await self._throttle()

        if not tickers:
            raise RuntimeError(f"No ticker data for {symbol}")

        t = tickers[0]
        mid = safe_mid(t.bid, t.ask)
        return UnderlyingQuote(
            symbol=symbol.upper(),
            bid=t.bid,
            ask=t.ask,
            last=t.last or mid,
            mid=mid or t.last,
        )

    async def get_option_quote(self, req: OptionContractIn) -> OptionQuote:
        """Fetch a robust quote for a single option contract.

        Parameters
        ----------
        req:
            Contract specification including symbol, expiry, right, and strike.
        """

        if self.settings.app_mock_mode or IB is None:
            # Simple deterministic smile around last=37
            atm = 37.0
            d = abs(float(req.strike) - atm)
            base = 0.6 + 0.04 * d + 0.001 * d * d
            est_mid = max(0.05, round(base, 2))
            return OptionQuote(
                symbol=req.symbol.upper(),
                expiry=req.expiry,
                right=req.right,
                strike=req.strike,
                bid=round(est_mid - 0.05, 2),
                ask=round(est_mid + 0.05, 2),
                last=est_mid,
                mid=est_mid,
                iv=0.9,
            )

        await self._ensure_connected()
        assert self._ib is not None

        expiry_ib = datetime.fromisoformat(req.expiry).strftime("%Y%m%d")
        contract = Option(
            req.symbol.upper(),
            expiry_ib,
            float(req.strike),
            req.right,
            exchange="SMART",
            currency="USD",
        )
        self._ib.qualifyContracts(contract)
        tickers = await self._ib.reqTickersAsync(contract)
        await self._throttle()

        if not tickers:
            raise RuntimeError("No ticker data for option contract")

        t = tickers[0]
        mid = safe_mid(t.bid, t.ask)
        return OptionQuote(
            symbol=req.symbol.upper(),
            expiry=req.expiry,
            right=req.right,
            strike=req.strike,
            bid=t.bid,
            ask=t.ask,
            mid=mid,
        )


