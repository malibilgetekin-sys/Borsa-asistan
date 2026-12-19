"""Experimental order-flow ranking, not a calibrated trading signal."""

def rank(quotes, books, trades, now, max_age, universe):
    def fresh(x):
        return x and 0 <= now-x['exchange_ts_ms'] <= max_age
    rows=[]
    covered=0
    for symbol in sorted(set(universe)):
        q,b=quotes.get(symbol),books.get(symbol)
        if not fresh(q) or not fresh(b) or q['source'] != b['source'] or q['source']=='UNVERIFIED':
            continue
        source=q['source']
        if not isinstance(source,str) or not source.strip() or source.strip().upper() in ('UNVERIFIED','NONE','NULL','UNKNOWN'):
            continue
        if len(trades.get(symbol,[]))>=1000:
            continue
        if not q['bid'] or not q['ask'] or q['bid'] != b['bids'][0]['price'] or q['ask'] != b['asks'][0]['price']:
            continue
        ts=[t for t in trades.get(symbol,[]) if fresh(t) and t['source']==q['source']]
        # Fail closed without provider-issued execution IDs. Conflicting duplicates invalidate the window.
        unique={}
        invalid=False
        for t in ts:
            ident=t.get('execution_id')
            if not isinstance(ident,str) or not ident.strip():
                invalid=True; break
            signature=(t['exchange_ts_ms'],t.get('price'),t['quantity'],t['aggressor_side'])
            if ident in unique and unique[ident][0]!=signature:
                invalid=True; break
            unique[ident]=(signature,t)
        if invalid: continue
        ts=[v[1] for v in unique.values()]
        if len(ts)<5 or any(t['aggressor_side']=='UNKNOWN' for t in ts):
            continue
        covered+=1
        buy=sum(t['quantity'] for t in ts if t['aggressor_side']=='BUY')
        sell=sum(t['quantity'] for t in ts if t['aggressor_side']=='SELL')
        bid=sum(x['quantity'] for x in b['bids'][:5]); ask=sum(x['quantity'] for x in b['asks'][:5])
        flow=(buy-sell)/(buy+sell); depth=(bid-ask)/(bid+ask)
        spread=(q['ask']-q['bid'])/q['last']
        if spread>0.005 or flow*depth<=0: continue
        score=round(100*(0.7*flow+0.3*depth),2)
        rows.append({'symbol':symbol,'pressure_score':score,'trade_count':len(ts),'source':q['source']})
    return {'experimental':True,'observed_ms':now,'covered':covered,'universe_size':len(set(universe)), 'qualified':len(rows), 'buy_pressure':sorted((r for r in rows if r['pressure_score']>0),key=lambda r:-r['pressure_score'])[:5], 'sell_pressure':sorted((r for r in rows if r['pressure_score']<0),key=lambda r:r['pressure_score'])[:5]}
