"""Opt-in quote hook. No provider credentials or inferred session/ATR inputs."""
from position_dispatch import dispatch

class PositionPipeline:
    def __init__(self, state, source, context):
        self.state, self.source, self.context = state, source, context
    def on_quote(self, quote, now, max_age):
        if quote.get('status') != 'LIVE':
            return []
        if quote.get('source') != self.source or not self.source or self.source == 'UNVERIFIED':
            return []
        ts_quote = quote.get('exchange_ts_ms')
        if type(ts_quote) is not int or not 0 <= now-ts_quote <= max_age:
            return []
        ctx = self.context(quote['symbol'], ts_quote)
        if not isinstance(ctx, dict) or ctx.get('continuous') is not True:
            return []
        ts = ctx.get('as_of_ms')
        if type(ts) is not int or not 0 <= quote['exchange_ts_ms']-ts <= max_age:
            return []
        if not all(k in ctx for k in ('atr', 'multiplier', 'levels')):
            return []
        return dispatch(self.state, quote, now=now, max_age=max_age, source=self.source,
                        atr=ctx['atr'], multiplier=ctx['multiplier'], levels=ctx['levels'], continuous=True)
