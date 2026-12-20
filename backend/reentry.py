"""Experimental re-entry economics filter; no order execution or live signal."""
from decimal import Decimal, InvalidOperation

def evaluate(exit_price, entry_ask, target_bid, stop_bid, quantity, buy_fee, sell_fee, *, confirmed_recovery=False, slippage=0):
    try:
        e,a,t,s,q,b,f = map(lambda x: Decimal(str(x)), (exit_price,entry_ask,target_bid,stop_bid,quantity,buy_fee,sell_fee))
        if not all(x.is_finite() for x in (e,a,t,s,q,b,f)):
            raise ValueError('nonfinite')
        if not (0<s<a<t and e>0 and q>0 and q==q.to_integral_value() and 0<=b<1 and 0<=f<1):
            raise ValueError('invalid inputs')
        slip=Decimal(str(slippage))
        if not slip.is_finite() or not 0<=slip<1:
            raise ValueError('invalid slippage')
        cost=a*q*(1+b)*(1+slip)
        saved=e*q*(1-f)-cost
        reward=t*q*(1-f)*(1-slip)-cost
        risk=cost-s*q*(1-f)*(1-slip)
        ratio=reward/risk
        eligible=confirmed_recovery is True and saved>0 and reward>0 and ratio>=2
        return {'experimental':True,'eligible':eligible,'cash_saved':str(saved),'net_reward':str(reward),'net_risk':str(risk),'reward_risk':str(ratio)}
    except (InvalidOperation, ValueError, TypeError, ArithmeticError):
        return {'experimental':True,'eligible':False,'reason':'invalid_inputs'}
