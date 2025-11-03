#!/usr/bin/env bash
curl -s "http://localhost:8000/market/chain?symbol=AAPL&expiry=20251219&right=C" | jq .


