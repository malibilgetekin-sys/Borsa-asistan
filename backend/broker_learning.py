"""Observed broker flows only. One completed, non-overlapping 60s lot window per sample."""
import hashlib
import zlib
import json
from collections import OrderedDict
from itertools import combinations
from statistics import correlation,StatisticsError
from research import number

MINUTE=60000
HORIZON=5*MINUTE


def leaders(entries,amounts=None):
    amounts={} if amounts is None else amounts
    if not isinstance(amounts,dict) or not set(amounts)<=set(entries):
        raise ValueError('unknown purchase turnover')
    if not entries or any(not number(x) or x<0 for side in entries.values() for x in side):
        raise ValueError('invalid lots')
    gross=sum(b+s for b,s in entries.values())
    if not gross and amounts:raise ValueError("no purchases")
    if not gross:return []
    result=[]
    for code,(buy,sell) in entries.items():
        if code in amounts and not (buy>0 and number(amounts[code]) and amounts[code]>0):
            raise ValueError('invalid purchase turnover')
        size=buy+sell
        if size*len(entries)<gross:continue
        row=dict(code=code,buy=buy,sell=sell,net=buy-sell,gross=size,
                 share_pct=round(100*size/gross,3))
        if code in amounts:row['buy_vwap_try']=round(amounts[code]/buy,6)
        result.append(row)
    return sorted(result,key=lambda r:(-r['gross'],r['code']))


def sign(x):
    return (x>0)-(x<0)


class Engine:
    def __init__(self,vault):
        self.vault=vault
        self.db=vault.db
        self.db.execute('CREATE TABLE IF NOT EXISTS broker_memory(k TEXT PRIMARY KEY, body BLOB NOT NULL)')
        self.latest={}
        self.cache=OrderedDict()

    def unpack(self,blob):
        import base64
        obj=self.vault.open(blob)
        return json.loads(zlib.decompress(base64.b64decode(obj['broker_v1'])))

    def pack(self,state):
        import base64
        raw=json.dumps(state,allow_nan=False,separators=(',',':')).encode()
        compressed=base64.b64encode(zlib.compress(raw,1)).decode()
        return self.vault.seal(json.dumps(dict(broker_v1=compressed)).encode())

    def invalidate(self):
        self.latest.clear()

    def archive(self,isin,source):
        key=hashlib.sha256(json.dumps([isin,source]).encode()).hexdigest()
        found=self.db.execute('SELECT body FROM broker_memory WHERE k=?',(key,)).fetchone()
        if not found:return None
        state=self.unpack(found[0])
        if state['k']!=key:raise ValueError('identity mismatch')
        rows=state['history']
        return dict(status='ARCHIVE',source=source,as_of_ms=rows[-1]['ts'],
                    tested=state['tested'],hits=state['hits'],missing=state['missed'],
                    recent=[dict(time=h['ts'],direction=h['forecast'],change=h['return_pct'])
                            for h in rows if h['forecast'] and 'return_pct' in h][-20:])

    def observe(self,symbol,isin,quote,flow,session,now,age):
        # Caller authenticates source and trading context before entry.
        ts=flow['exchange_ts_ms']
        qt=quote['exchange_ts_ms']
        if (not session or not isin or quote['symbol']!=symbol or flow['symbol']!=symbol
            or flow['source']!=quote['source'] or flow.get('window_ms')!=MINUTE
            or not 0<=now-ts<=age or not 0<=now-qt<=age or abs(ts-qt)>1000
            or not number(quote['last']) or quote['last']<=0):
            self.latest.pop(symbol,None)
            return
        key=hashlib.sha256(json.dumps([isin,flow['source']]).encode()).hexdigest()
        state=self.cache.pop(key,None)
        if state is None:
            found=self.db.execute('SELECT body FROM broker_memory WHERE k=?',(key,)).fetchone()
            state=self.unpack(found[0]) if found else dict(k=key,history=[],scores={},tested=0,hits=0,missed=0)
            if state['k']!=key:raise ValueError('identity mismatch')
        history=state['history']
        if history and ts-history[-1]['ts']<MINUTE:
            self.cache[key]=state
            if ts!=history[-1]['ts']:self.latest.pop(symbol,None)
            return
        rows=leaders(flow['lots'],flow.get('buy_try'))
        # A truncated or unbalanced list is descriptive only, not a training sample.
        if sum(b for b,_ in flow['lots'].values())!=sum(s for _,s in flow['lots'].values()):
            self.latest.pop(symbol,None)
            return
        nets={code:b-s for code,(b,s) in flow['lots'].items()}
        price=quote['last']
        scores=state['scores']
        recent=state.setdefault('recent',[])
        for code in list(scores):
            if ts-scores[code]['last']>30*86400000:del scores[code]
        for old in reversed(history):
            delta=ts-old['ts']
            if delta<HORIZON:continue
            if old.get('closed'):break
            old['closed']=True
            if (delta!=HORIZON or old['session']!=session or
                not HORIZON-1000<=qt-old['qt']<=HORIZON+1000):
                state['missed']+=1
                continue
            change=100*(price/old['price']-1)
            old['return_pct']=round(change,5)
            if old['forecast']:
                state['tested']+=1
                hit=int(sign(change)==old['forecast'])
                state['hits']+=hit
                recent.append(hit)
                del recent[:-30]
            for code in old['leaders']:
                side=sign(old['nets'][code])
                if not side:continue
                score=scores.setdefault(code,dict(n=0,hits=0,weight=0.,edge=0.,last=ts))
                decay=.95**max(1,(ts-score['last'])/MINUTE)
                score['last']=ts
                score['move_sum']=score.get('move_sum',0.)+side*change
                score['n']+=1
                score['hits']+=int(side==sign(change))
                score['weight']=decay*score['weight']+1
                score['edge']=decay*score['edge']+side*sign(change)
        previous=history[-1] if history and history[-1]['session']==session and ts-history[-1]['ts']==MINUTE else None
        # Require sustained evidence. Old observations decay even if the broker disappears.
        votes=[]
        for r in rows:
            code=r['code']
            before=previous['nets'].get(code) if previous else None
            r['turn']=before is not None and before*r['net']<0
            r['lot_per_min']=r['gross']
            # Five contiguous minutes only. No forward fill of absent turnover.
            if 'buy_vwap_try' in r and len(history)>=4:
                bought=r['buy']
                turnover=flow['buy_try'][code]
                for i,h in enumerate(reversed(history[-4:]),1):
                    if ts-h['ts']!=i*MINUTE or session!=h['session'] or code not in h['lots']:
                        break
                    qty=h['lots'][code][0]
                    if qty and code not in (h['buy_try'] or {}):break
                    bought+=qty
                    if qty:turnover+=h['buy_try'][code]
                else:
                    r['buy_vwap_5m_try']=round(turnover/bought,6)
            r['repeat']=bool(r['net'] and len(history)>=3 and all(
                h['session']==session and ts-h['ts']==i*MINUTE and h['nets'].get(code)==r['net']
                for i,h in enumerate(reversed(history[-3:]),1)))
            r['alternating']=bool(r['net'] and len(history)>=5 and all(
                h['session']==session and ts-h['ts']==i*MINUTE and h['nets'].get(code)==(-1)**i*r['net']
                for i,h in enumerate(reversed(history[-5:]),1)))
            score=scores.get(code)
            if score:
                r.update(samples=score['n'],aligned=score['hits'],
                         mean_signed_move_pct=round(score['move_sum']/score['n'],4))
                strength=score['weight']*.95**((ts-score['last'])/MINUTE)
                edge=score['edge']/score['weight']
                if strength>=10 and abs(edge)>=.25 and r['net']:
                    votes.append((sign(r['net'])*edge,r['gross']))
        signal=sum(v*w for v,w in votes)/sum(w for _,w in votes) if len(votes)>=2 else None
        forecast=sign(signal) if signal is not None and abs(signal)>=.25 else 0
        history.append(dict(ts=ts,qt=qt,session=session,price=price,nets=nets,lots=flow['lots'],buy_try=flow.get('buy_try'),
                            leaders=[r['code'] for r in rows],forecast=forecast))
        del history[:-120]
        pairs=[]
        for a,b in combinations([r['code'] for r in rows[:10]],2):
            matched=[(h['nets'][a],h['nets'][b]) for h in history[-30:]
                     if h['session']==session and a in h['nets'] and b in h['nets']]
            if len(matched)<10:continue
            try:value=correlation(*zip(*matched))
            except StatisticsError:continue
            pairs.append(dict(a=a,b=b,r=round(value,3),samples=len(matched)))
        data=self.pack(state)
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO broker_memory VALUES(?,?)',(key,data))
        self.cache[key]=state
        self.cache.move_to_end(key)
        if len(self.cache)>32:self.cache.popitem(last=False)
        if not rows:
            self.latest.pop(symbol,None)
            return
        self.latest={s:r for s,r in self.latest.items() if r['expires']>now}
        self.latest[symbol]=dict(source=flow['source'],isin=isin,session=session,ts=ts,expires=min(ts,qt)+age,
            leaders=rows,pairs=sorted(pairs,key=lambda p:-abs(p['r']))[:5],
            usable=bool(forecast and len(recent)>=10 and sum(recent)/len(recent)>=.6),
            recent_hits=sum(recent),recent_count=len(recent),
            forecast=forecast,tested=state['tested'],hits=state['hits'],missing=state['missed'],
            horizon_minutes=5,turn=any(r['turn'] for r in rows),
            caution='İstatistiksel ilişki. Robot tespiti, nedensellik veya gerçekleşmiş getiri değildir.')

    def view(self,symbol,q,ctx,now):
        r=self.latest.get(symbol)
        if not (r and q and ctx and ctx.get('continuous') and ctx.get('session')==r['session']
                and r['source']==q['source'] and r['ts']<=now<r['expires']
                and abs(q['exchange_ts_ms']-r['ts'])<=1000):return None
        return r
