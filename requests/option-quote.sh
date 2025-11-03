#!/usr/bin/env bash
curl -s "http://localhost:8000/market/option-quote?symbol=AAPL&expiry=20251219&strike=100&right=C" | jq .


