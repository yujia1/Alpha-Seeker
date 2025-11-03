#!/usr/bin/env bash
curl -s \
  -H "Content-Type: application/json" \
  -X POST \
  -d '{
  "symbol": "QBTS",
  "exchange": "SMART",
  "currency": "USD",
  "expiry": "20251107",
  "priceMin": 15.0,
  "priceMax": 60.0,
  "priceStep": 0.5,
  "strategyA": { "qtyLong":1, "kHigh":45, "qtyShort":1, "kLow":35, "premLong": 2.0, "premShort": 5.0 },
  "strategyB": { "qtyShort":1, "kLow":40, "qtyLong":1, "kHigh":45, "premShort": 2.1, "premLong": 0.9 },
  "strategyC": { "sharesShort":200, "shortEntry":35.04, "qtyCalls":2, "kCall":45, "premCall": 0.5 }
}' \
  http://localhost:8000/strategies/compare | jq .


