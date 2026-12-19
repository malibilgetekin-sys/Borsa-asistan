"""Experimental scan; reversal confirmation is separate from pressure ranking."""
from scanner import rank
from reversal import detect


def scan(quotes, books, trades, now, max_age, universe):
    universe = sorted(set(universe))
    result = rank(quotes, books, trades, now, max_age, universe)
    reversals = []
    for symbol in universe:
        q = quotes.get(symbol)
        if not q or not 0 <= now-q['exchange_ts_ms'] <= max_age:
            continue
        rows = trades.get(symbol, [])
        # A full buffer may have truncated the observation window.
        if len(rows) >= 1000:
            continue
        event = detect(rows, now, q['source'])
        if event:
            reversals.append(dict(event, symbol=symbol, source=q['source']))
    result['reversals'] = reversals
    result['provider_verified'] = False
    return result
