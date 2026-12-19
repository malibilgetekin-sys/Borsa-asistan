"""Research-only evidence gate. No order generation or probability estimates."""
import math


def evaluate(symbol, technical, fundamental, flow, now_ms, max_market_age_ms=3000,
             max_fundamental_age_ms=180*86400000):
    def reject(reason):
        return {'symbol': symbol, 'status': 'WAIT', 'reason': reason, 'experimental': True}
    if not isinstance(symbol, str) or not symbol.strip():
        return reject('invalid_symbol')
    for row, age in ((technical,max_market_age_ms),(flow,max_market_age_ms),
                     (fundamental,max_fundamental_age_ms)):
        if not isinstance(row,dict) or row.get('symbol') != symbol or row.get('verified') is not True:
            return reject('missing_or_unverified_evidence')
        ts=row.get('available_ts_ms')
        if type(ts) is not int or type(now_ms) is not int or not 0 <= now_ms-ts <= age:
            return reject('stale_or_future_evidence')
    if technical.get('session') != flow.get('session') or not technical.get('session'):
        return reject('session_mismatch')
    if flow.get('continuous') is not True or technical.get('eligible') is not True:
        return reject('market_filter')
    score=flow.get('pressure_score')
    if type(score) not in (int,float) or not math.isfinite(score) or not 0 < score <= 100:
        return reject('flow_not_confirmed')
    equity=fundamental.get('equity')
    if type(equity) not in (int,float) or not math.isfinite(equity) or equity <= 0:
        return reject('equity_missing_or_nonpositive')
    return {'symbol':symbol,'status':'RESEARCH_CANDIDATE','reason':'evidence_gate_passed',
            'experimental':True}
