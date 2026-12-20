"""Pure experimental re-entry filter; no orders or provider verification."""
from reversal import detect
from reentry import evaluate


def monitor(symbol, quote, trades, now, max_age, exit_price, target_bid, stop_bid, quantity, buy_fee, sell_fee, *, exit_ts, continuous, slippage=0):
    unavailable = {'experimental': True, 'eligible': False, 'reason': 'unconfirmed_market_data'}
    try:
        if continuous is not True or not quote or quote['symbol'] != symbol or not 0 <= now-quote['exchange_ts_ms'] <= max_age or not 0 <= now-exit_ts or len(trades)>=1000:
            return unavailable
        if not 0<quote['bid']<quote['ask'] or (quote['ask']-quote['bid'])/quote['bid'] > .015:
            return unavailable
        source=quote['source']
        if any(t.get('symbol') != symbol for t in trades):
            return unavailable
        rows=[t for t in trades if t['exchange_ts_ms']>exit_ts]
        event=detect(rows, now, source)
        if not event or event['direction']!='UP' or not 0<quote['bid']<=quote['ask']:
            return unavailable
        return evaluate(exit_price, quote['ask'], target_bid, stop_bid, quantity, buy_fee, sell_fee, confirmed_recovery=True,slippage=slippage)
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return unavailable
