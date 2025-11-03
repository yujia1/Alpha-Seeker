import os
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.config import get_settings


def test_e2e_smoke():
    os.environ["APP_MOCK_MODE"] = "true"
    try:
        get_settings.cache_clear()  # type: ignore[attr-defined]
    except Exception:
        pass
    client = TestClient(app)

    r = client.get("/health")
    assert r.status_code == 200

    r = client.get("/market/underlying", params={"symbol": "QBTS"})
    assert r.status_code == 200

    body = {
        "symbol": "QBTS",
        "expiry": "20251107",
        "priceMin": 15,
        "priceMax": 60,
        "priceStep": 1,
        "strategyA": {"qtyLong": 1, "kHigh": 35, "qtyShort": 1, "kLow": 30, "premLong": None, "premShort": None},
        "strategyB": {"qtyShort": 1, "kLow": 40, "qtyLong": 1, "kHigh": 45, "premShort": None, "premLong": None},
        "strategyC": {"sharesShort": 200, "shortEntry": 35.04, "qtyCalls": 2, "kCall": 45, "premCall": None},
    }
    r = client.post("/strategies/compare", json=body)
    assert r.status_code == 200
    data = r.json()
    assert "prices" in data and "series" in data and "summaries" in data


