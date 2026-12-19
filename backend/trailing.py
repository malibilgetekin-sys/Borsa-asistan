"""Experimental long trailing-stop calculation; no orders or live feed."""
from decimal import Decimal


def trailing_stop(previous_stop, high_water, atr, multiplier, target, valid_levels, *, fresh, continuous):
    if not fresh or not continuous:
        return None
    old, high, volatility, factor, ceiling = map(lambda x: Decimal(str(x)), (previous_stop, high_water, atr, multiplier, target))
    if not all(x.is_finite() and x > 0 for x in (old, high, volatility, factor, ceiling)) or old >= ceiling:
        raise ValueError('invalid trailing inputs')
    levels = [Decimal(str(x)) for x in valid_levels]
    if not levels or not all(x.is_finite() and x > 0 for x in levels) or any(a >= b for a,b in zip(levels,levels[1:])):
        raise ValueError('invalid exchange levels')
    if old not in levels:
        raise ValueError('previous stop not in exchange levels')
    raw = high - volatility * factor
    candidates = [x for x in levels if old <= x <= raw and x < ceiling and x < high]
    return max(candidates, default=old)
