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


def _count_zero_crossings(series):
    crossings = 0
    prev = series[0]
    for x in series[1:]:
        if (prev <= 0 and x > 0) or (prev >= 0 and x < 0):
            crossings += 1
        prev = x
    return crossings


def test_compare_with_mock_premiums_and_formulas():
    client = _client()

    body = {
        "symbol": "QBTS",
        "exchange": "SMART",
        "currency": "USD",
        "expiry": "20251107",
        "priceMin": 15.0,
        "priceMax": 60.0,
        "priceStep": 0.5,
        # Long Put Spread: choose premLong > premShort to create a net debit
        "strategyA": {"qtyLong": 1, "kHigh": 45, "qtyShort": 1, "kLow": 35, "premLong": 5.0, "premShort": 2.0},
        "strategyB": {"qtyShort": 1, "kLow": 40, "qtyLong": 1, "kHigh": 45, "premShort": 2.1, "premLong": 0.9},
        "strategyC": {"sharesShort": 200, "shortEntry": 35.04, "qtyCalls": 2, "kCall": 45, "premCall": 0.5},
    }

    r = client.post("/strategies/compare", json=body)
    assert r.status_code == 200
    res = r.json()

    prices = res["prices"]
    assert isinstance(prices, list) and len(prices) > 3

    for key in ["A", "B", "C"]:
        assert key in res["series"]
        assert len(res["series"][key]) == len(prices)

    # Breakeven monotonicity (at most one zero crossing)
    for key in ["A", "B", "C"]:
        crossings = _count_zero_crossings(res["series"][key])
        assert crossings <= 1

    # A: Long Put Spread => width=10 => 1000; netDebit = (5-2)*100 = 300
    a_summary = res["summaries"]["A"]
    assert a_summary.get("netDebit") == 300 or a_summary.get("netCredit") == 300
    assert round(a_summary["maxGain"], 6) == 700
    assert round(a_summary["maxLoss"], 6) == 300
    assert abs(a_summary["breakeven"] - 42.0) < 1e-6

    # B: short 40 / long 45 with netCredit = (2.1-0.9)*100 = 120, width=5 => maxLoss=380
    b_summary = res["summaries"]["B"]
    assert b_summary.get("netCredit") == 120 or b_summary.get("netDebit") == 120
    assert round(b_summary["maxGain"], 6) == 120
    assert round(b_summary["maxLoss"], 6) == 380

    # C hedge ratio
    c_summary = res["summaries"]["C"]
    assert round(c_summary["hedgeRatio"], 6) == 1.0
    # C breakeven is closest-to-zero on grid
    import math
    idx = min(range(len(res["series"]["C"])), key=lambda i: abs(res["series"]["C"][i]))
    assert math.isclose(res["prices"][idx], c_summary["approxBreakeven"], rel_tol=1e-6)


