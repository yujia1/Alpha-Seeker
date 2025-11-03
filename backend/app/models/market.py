"""Market-related Pydantic models."""

from typing import Optional
from pydantic import BaseModel, Field


class OptionContractIn(BaseModel):
    """Input schema describing an option contract to quote."""

    symbol: str = Field(..., description="Underlying ticker symbol, e.g. AAPL")
    expiry: str = Field(..., description="Expiry in ISO date format YYYY-MM-DD")
    right: str = Field(..., pattern="^(C|P)$", description="Option right: C or P")
    strike: float = Field(..., gt=0, description="Option strike price")


class OptionQuote(BaseModel):
    """Option quote with greeks when available."""

    symbol: Optional[str] = None
    expiry: Optional[str] = None
    right: Optional[str] = None
    strike: Optional[float] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    last: Optional[float] = None
    mid: Optional[float] = None
    iv: Optional[float] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None


class OptionChainItem(BaseModel):
    """An item in an option chain for a specific strike."""

    strike: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    last: Optional[float] = None
    iv: Optional[float] = None
    oi: Optional[int] = None
    volume: Optional[int] = None


class UnderlyingQuote(BaseModel):
    """Underlying quote with robust mid and close."""

    symbol: str
    bid: Optional[float] = None
    ask: Optional[float] = None
    last: Optional[float] = None
    close: Optional[float] = None
    mid: Optional[float] = None
    iv: Optional[float] = None


