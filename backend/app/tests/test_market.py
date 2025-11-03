import os
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def _client() -> TestClient:
    os.environ["APP_MOCK_MODE"] = "true"
    try:
        get_settings.cache_clear()  # type: ignore[attr-defined]
    except Exception:
        pass
    return TestClient(app)


def test_health_and_underlying_and_option_quote():
    client = _client()

    r = client.get("/health")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"

    # IB health should respond even if not connected
    r = client.get("/health/ib")
    assert r.status_code == 200


    r = client.get("/market/underlying", params={"symbol": "AAPL"})
    assert r.status_code == 200
    data = r.json()
    assert data["symbol"] == "AAPL"
    assert data.get("last") is not None
    assert data.get("close") is not None
    assert data.get("iv") is None
    assert r.headers.get("X-Mock-Mode") == "true"

    r = client.get(
        "/market/option-quote",
        params={
            "symbol": "AAPL",
            "expiry": "20251219",
            "strike": 100,
            "right": "C",
        },
    )
    assert r.status_code == 200
    oq = r.json()
    for k in ["bid", "ask", "last", "mid"]:
        assert k in oq
    assert r.headers.get("X-Mock-Mode") == "true"

    r = client.get(
        "/market/chain",
        params={"symbol": "AAPL", "expiry": "20251219", "right": "C", "strikesCsv": "95,100,105"},
    )
    assert r.status_code == 200
    chain = r.json()
    assert isinstance(chain, list) and len(chain) == 3
    assert r.headers.get("X-Mock-Mode") == "true"


