"""Pure long-position alarm evaluation; no execution or delivery."""
from decimal import Decimal

def evaluate(price, stop, target, ticks_below_price, previous_stop, *, fresh, continuous):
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
    if len(ladder)!=3 or not all(x.is_finite() and x>0 for x in ladder) or not p>ladder[0]>ladder[1]>ladder[2]:
        raise ValueError('three descending valid exchange ticks required')
    return 'NEAR_STOP' if s>=ladder[2] else 'NONE'
