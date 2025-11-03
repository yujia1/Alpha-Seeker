import math

from app.services.pricing import StrategyLeg, strategy_pnl, summarize, CONTRACT_MULTIPLIER, vectorized_underlying_pnl


def test_long_put_spread_formulas():
    prices = [i for i in range(20, 61, 5)]
    qty_long, k_high = 1, 45
    qty_short, k_low = 1, 35
    prem_long, prem_short = 3.0, 1.0

    legs = [
        StrategyLeg(right='P', strike=k_high, quantity=qty_long, side='long', premium=prem_long),
        StrategyLeg(right='P', strike=k_low, quantity=qty_short, side='short', premium=prem_short),
    ]
    pnl, net = strategy_pnl(prices, legs)
    be, mxg, mxl = summarize(prices, pnl)

    width = (k_high - k_low) * CONTRACT_MULTIPLIER * qty_long
    net_debit = abs(net) if net < 0 else 0.0
    assert math.isclose(mxg, width - net_debit, rel_tol=1e-6)
    assert math.isclose(mxl, -net_debit, rel_tol=1e-6)
    assert math.isclose(be, k_high - (prem_long - prem_short), rel_tol=1e-6)


def test_short_call_spread_formulas():
    prices = [i for i in range(20, 61, 5)]
    qty_short, k_low = 1, 40
    qty_long, k_high = 1, 45
    prem_short, prem_long = 2.1, 0.9

    legs = [
        StrategyLeg(right='C', strike=k_low, quantity=qty_short, side='short', premium=prem_short),
        StrategyLeg(right='C', strike=k_high, quantity=qty_long, side='long', premium=prem_long),
    ]
    pnl, net = strategy_pnl(prices, legs)
    be, mxg, mxl = summarize(prices, pnl)

    net_credit = net if net > 0 else 0.0
    width = (k_high - k_low) * CONTRACT_MULTIPLIER * qty_short
    assert math.isclose(mxg, net_credit, rel_tol=1e-6)
    assert math.isclose(mxl, -(width - net_credit), rel_tol=1e-6)
    assert math.isclose(be, k_low + (prem_short - prem_long), rel_tol=1e-6)


def test_short_plus_protective_calls():
    prices = [i for i in range(20, 61, 5)]
    shares_short = 200
    short_entry = 35.0
    qty_calls = 2
    k_call = 45
    prem_call = 0.5

    # Options leg
    from app.services.pricing import vectorized_leg_pnl
    pnl_calls = vectorized_leg_pnl(prices, right='C', strike=k_call, quantity=qty_calls, side='long', premium=prem_call)
    # Stock leg
    pnl_stock = vectorized_underlying_pnl(prices, entry_price=short_entry, shares=-abs(shares_short))
    combined = [a + b for a, b in zip(pnl_calls, pnl_stock)]
    be, _, _ = summarize(prices, combined)

    # Check a few points vs formula
    S = 60
    idx = prices.index(S)
    stock_pnl = (short_entry - S) * shares_short
    calls_pnl = max(S - k_call, 0) * CONTRACT_MULTIPLIER * qty_calls - prem_call * CONTRACT_MULTIPLIER * qty_calls
    assert math.isclose(combined[idx], stock_pnl + calls_pnl, rel_tol=1e-6)
    # breakeven closest to zero on grid
    assert prices[min(range(len(combined)), key=lambda i: abs(combined[i]))] == be


