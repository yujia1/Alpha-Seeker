#!/usr/bin/env bash
curl -s "http://localhost:8000/market/underlying?symbol=AAPL" | jq .


