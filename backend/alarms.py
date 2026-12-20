"""Pure long-position alarm evaluation; no execution or delivery."""
from decimal import Decimal

def evaluate(price, stop, target, ticks_below_price, previous_stop, *, fresh, continuous, warning_ticks=3):
    if not fresh or not continuous:
        return 'DATA_UNAVAILABLE'
    p,s,t,old = (Decimal(str(x)) for x in (price,stop,target,previous_stop))
    if not all(x.is_finite() and x>0 for x in (p,s,t,old)) or t<=max(s,old):
        raise ValueError('invalid levels')
    s=max(s,old)  # trailing stop cannot move down
    if p<=s: return 'STOP'
    if p>=t: return 'TARGET'
    # Actual exchange tick ladder supplied by caller, not order-book depth.
    ladder=[Decimal(str(x)) for x in ticks_below_price]
    if (type(warning_ticks) is not int or not 1<=warning_ticks<=20 or len(ladder)!=warning_ticks
            or not all(x.is_finite() and x>0 for x in ladder) or p<=ladder[0]
            or any(a<=b for a,b in zip(ladder,ladder[1:]))):
        raise ValueError('descending valid exchange ticks required')
    return 'NEAR_STOP' if s>=ladder[-1] else 'NONE'
