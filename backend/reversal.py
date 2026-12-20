"""Experimental executed-flow reversal detector; not a trading recommendation."""
from math import isfinite


def detect(trades, now, source, window_ms=30000):
    if not source or source == 'UNVERIFIED' or window_ms <= 0:
        return None
    unique = {}
    for t in trades:
        if t.get('source') != source:
            continue
        stamp = t['exchange_ts_ms']
        if not now-2*window_ms < stamp <= now:
            continue
        ident = t.get('execution_id')
        side, qty, price = t['aggressor_side'], t['quantity'], t['price']
        if not isinstance(ident, str) or not ident.strip() or side not in ('BUY','SELL') or not isfinite(qty) or not isfinite(price) or min(qty,price)<=0:
            return None
        sig = (stamp, side, qty, price)
        if ident in unique and unique[ident] != sig:
            return None
        unique[ident] = sig
    old = sorted(v for v in unique.values() if v[0]<=now-window_ms)
    new = sorted(v for v in unique.values() if v[0]>now-window_ms)
    if min(len(old),len(new))<5 or now-new[-1][0]>min(3000,window_ms):
        return None
    # A single large print or one terminal price spike must not confirm a turn.
    for group in (old,new):
        if max(r[2] for r in group)>0.6*sum(r[2] for r in group):
            return None
    def flow(rows):
        return sum(q if s=='BUY' else -q for _,s,q,_ in rows)/sum(q for _,_,q,_ in rows)
    a,b=flow(old),flow(new)
    # Equal timestamps do not establish chronological price direction.
    if new[0][0]==new[-1][0] or len({r[3] for r in new if r[0]==new[0][0]})>1 or len({r[3] for r in new if r[0]==new[-1][0]})>1:
        return None
    change=new[-1][3]-new[0][3]
    direction='UP' if a<=-.3 and b>=.3 and change>0 else 'DOWN' if a>=.3 and b<=-.3 and change<0 else None
    from statistics import median
    width=max(2,len(new)//3)
    if change*(median(t[3] for t in new[-width:])-median(t[3] for t in new[:width]))<=0:
        return None
    if not any(change*(r[3]-new[0][3])>0 for r in new[1:-1]):
        return None
    return {'experimental':True,'direction':direction,'previous_flow':a,'current_flow':b,'trade_count':len(unique)} if direction else None
