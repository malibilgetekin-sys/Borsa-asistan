"""Pure integration of trailing calculation and alarm evaluation for long positions."""
from decimal import Decimal
from alarms import evaluate
from trailing import trailing_stop


def monitor(price, previous_stop, high_water, atr, multiplier, target, valid_levels, *, fresh, continuous, warning_ticks=3):
    if not fresh or not continuous:
        return {'state': 'DATA_UNAVAILABLE', 'stop': previous_stop, 'high_water': high_water}
    p, old, high, t = map(lambda x: Decimal(str(x)), (price, previous_stop, high_water, target))
    if not all(x.is_finite() and x > 0 for x in (p, old, high, t)) or old >= t:
        raise ValueError('invalid position')
    if high <= old or high >= t:
        raise ValueError('invalid high water')
    # Existing stop/target takes priority over recalculation.
    if p <= old or p >= t:
        return {'state': evaluate(p, old, t, [], old, fresh=True, continuous=True), 'stop': old, 'high_water': max(high,p)}
    levels = [Decimal(str(x)) for x in valid_levels]
    if not levels or not all(x.is_finite() and x > 0 for x in levels) or any(a >= b for a,b in zip(levels,levels[1:])) or p not in levels or old not in levels:
        raise ValueError('invalid price ladder')
    high = max(high,p)
    stop = trailing_stop(old, high, atr, multiplier, t, levels, fresh=True, continuous=True)
    # Do not retrospectively trigger a newly raised stop on a falling quote.
    stop = max(old, min(stop, max(x for x in levels if x < p)))
    if type(warning_ticks) is not int or not 1<=warning_ticks<=20:
        raise ValueError('invalid tick count')
    below = [x for x in reversed(levels) if x < p][:warning_ticks]
    if len(below) < warning_ticks:
        return {'state': 'DATA_UNAVAILABLE', 'stop': old, 'high_water': high}
    distance=levels.index(p)-levels.index(stop)
    return {'ticks_to_stop':distance, 'reason':'ATR ve zirveye göre stop yükseltildi' if stop>old else 'Önceki stop korundu',
            'state': evaluate(p, stop, t, below, old, fresh=True, continuous=True, warning_ticks=warning_ticks), 'stop': stop, 'high_water': high}
