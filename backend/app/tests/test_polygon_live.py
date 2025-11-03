import os
import pytest
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import get_settings


pytestmark = pytest.mark.skipif(os.getenv("DATA_SOURCE", "ib").lower() != "polygon", reason="Polygon adapter disabled")

@pytest.fixture(autouse=True)
def _env_polygon(monkeypatch):
    monkeypatch.setenv("APP_MOCK_MODE", "false")
    monkeypatch.setenv("POLYGON_API_KEY", "test_key")
    try:
        get_settings.cache_clear()  # type: ignore[attr-defined]
    except Exception:
        pass


def test_underlying_mapping_httpx_mock(httpx_mock):
    # Mock Polygon underlying snapshot
    httpx_mock.add_response(
        url="https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/AAPL",
        json={
            "ticker": {
                "lastTrade": {"p": 123.45},
                "lastQuote": {"p": 123.4, "P": 123.5},
                "day": {"c": 120.0},
            }
        },
    )

    client = TestClient(app)
    r = client.get("/market/underlying", params={"symbol": "AAPL"})
    assert r.status_code == 200
    data = r.json()
    assert data["symbol"] == "AAPL"
    assert data["last"] == 123.45
    assert data["bid"] == 123.4
    assert data["ask"] == 123.5
    assert data["close"] == 120.0


def test_option_quote_mapping_httpx_mock(httpx_mock):
    # Mock Polygon option snapshot
    httpx_mock.add_response(
        url="https://api.polygon.io/v3/snapshot/options/AAPL/AAPL251107C00040000",
        json={
            "results": [{
                "last_quote": {"bid": {"price": 1.1}, "ask": {"price": 1.3}},
                "last_trade": {"price": 1.2},
                "greeks": {"iv": 0.55, "delta": 0.5, "gamma": 0.1, "theta": -0.02, "vega": 0.12}
            }]
        },
    )

    client = TestClient(app)
    r = client.get(
        "/market/option-quote",
        params={"symbol": "AAPL", "expiry": "20251107", "strike": 40, "right": "C"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["bid"] == 1.1 and data["ask"] == 1.3 and data["last"] == 1.2
    assert data["iv"] == 0.55 and data["delta"] == 0.5


def test_chain_mapping_and_429(httpx_mock):
    # Mock contracts list and per-contract snapshots
    httpx_mock.add_response(
        url="https://api.polygon.io/v3/reference/options/contracts",
        json={"results": [{"strike_price": 39}, {"strike_price": 40}, {"strike_price": 41}]},
    )

    # Snapshot for strike 40
    httpx_mock.add_response(
        url="https://api.polygon.io/v3/snapshot/options/AAPL/AAPL251107C00040000",
        json={"results": [{"last_quote": {"bid": {"price": 1.1}, "ask": {"price": 1.3}}, "last_trade": {"price": 1.2}, "greeks": {"iv": 0.55}}]},
    )
    # Snapshot for 39
    httpx_mock.add_response(
        url="https://api.polygon.io/v3/snapshot/options/AAPL/AAPL251107C00039000",
        json={"results": [{"last_quote": {"bid": {"price": 1.0}, "ask": {"price": 1.2}}, "last_trade": {"price": 1.1}, "greeks": {"iv": 0.5}}]},
    )
    # 429 for 41 to test rate limit handling
    httpx_mock.add_response(
        url="https://api.polygon.io/v3/snapshot/options/AAPL/AAPL251107C00041000",
        status_code=429,
        json={"error": "rate limit"},
    )

    client = TestClient(app)
    r = client.get(
        "/market/chain",
        params={"symbol": "AAPL", "expiry": "20251107", "right": "C"},
    )
    assert r.status_code in (200, 429)
    if r.status_code == 200:
        items = r.json()
        assert isinstance(items, list) and len(items) >= 2
        assert any(i.get("iv") is not None for i in items)
    else:
        data = r.json()
        assert data["detail"]["error"] == "RATE_LIMIT"


def test_cached_speed(httpx_mock):
    httpx_mock.add_response(
        url="https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/AAPL",
        json={"ticker": {"lastTrade": {"p": 123.45}, "lastQuote": {"p": 123.4, "P": 123.5}, "day": {"c": 120.0}}},
    )
    client = TestClient(app)
    # First call populates cache
    r1 = client.get("/market/underlying", params={"symbol": "AAPL"})
    assert r1.status_code == 200
    # Second call should be served from cache (polygon_service caches for 2s)
    start = time.perf_counter()
    r2 = client.get("/market/underlying", params={"symbol": "AAPL"})
    elapsed = (time.perf_counter() - start) * 1000
    assert r2.status_code == 200
    assert elapsed < 250.0


def test_health_polygon_ok(httpx_mock, monkeypatch):
    monkeypatch.setenv("APP_MOCK_MODE", "false")
    monkeypatch.setenv("POLYGON_API_KEY", "test_key")
    try:
        get_settings.cache_clear()  # type: ignore[attr-defined]
    except Exception:
        pass
    httpx_mock.add_response(
        url="https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/AAPL",
        json={"ticker": {"lastTrade": {"p": 111}, "lastQuote": {"p": 110, "P": 112}, "day": {"c": 109}}},
    )
    client = TestClient(app)
    r = client.get("/health/polygon")
    assert r.status_code == 200
    assert r.json()["connected"] is True and r.json()["auth"] is True


def test_health_polygon_unauthorized(httpx_mock, monkeypatch):
    monkeypatch.setenv("APP_MOCK_MODE", "false")
    monkeypatch.setenv("POLYGON_API_KEY", "bad_key")
    try:
        get_settings.cache_clear()  # type: ignore[attr-defined]
    except Exception:
        pass
    httpx_mock.add_response(
        url="https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/AAPL",
        status_code=401,
        json={"error": "unauthorized"},
    )
    client = TestClient(app)
    r = client.get("/health/polygon")
    assert r.status_code == 200
    data = r.json()
    assert data["connected"] is True and data["auth"] is False


