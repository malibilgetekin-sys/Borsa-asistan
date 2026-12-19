"""Explicit batch dispatch boundary; caller supplies verified instrument inputs."""
def dispatch(state, quote, *, now, max_age, source, atr, multiplier, levels, continuous):
    if not source or source == 'UNVERIFIED' or quote.get('source') != source or continuous is not True:
        return []
    ts = quote.get('exchange_ts_ms')
    if type(ts) is not int or not 0 <= now-ts <= max_age:
        return []
    symbol = quote['symbol']
    return state.update_batch(symbol, ts, quote['last'], atr, multiplier, levels)
