"""Research-only rules. Provider verification is injected in-process, never via JSON."""
from position_pipeline import PositionPipeline
from position_state import PositionState
from scanner import rank
from reentry_monitor import monitor


def decide(report, quote, pressure, ctx, held, verified):
    wait = dict(status='BEKLE',reason='Doğrulanmış ve eşzamanlı veri yetersiz')
    t, f = report.get('candles'), report.get('financial')
    if verified is not True or not all((t,f,quote,pressure,ctx)):
        return wait
    if f.get('sector_type') in ('bank','insurance','holding'):
        return dict(status='BEKLE',reason='Sektöre özgü karşılaştırılabilir finansal ölçütler eksik')
    if not ctx['continuous'] or not all(row['source']==quote['source'] for row in (t,pressure,ctx)):
        return wait
    price=quote['ask']
    if not price or not quote['bid'] or quote['bid']>=price or not t['atr']>0:
        return wait
    levels=ctx['levels']
    # Only valid exchange ticks. Fees and slippage are excluded from this gross scenario.
    stop=max((x for x in levels if x<=price-2*t['atr']),default=None)
    target=min((x for x in levels if x>=price+4*t['atr']),default=None)
    if not stop or not target or price not in levels:
        return wait
    ratio=(target-price)/(price-stop)
    flow=pressure['pressure_score']
    evidence=[t['trend']>0, t['volume_ratio']>1, f['free_cash']>0, f['margin']>0, flow>0]
    status,why='BEKLE','Teknik ve temel göstergeler ayrışıyor'
    if f['equity']<=0 or t['failed_breakout']:
        status,why='UZAK DUR','Özkaynak pozitif değil veya kırılım kapanışta korunmadı'
    elif held and flow<0 and t['trend']<0 and price<t['sma20']:
        status,why='SAT','Düşen eğilim ve satıcı baskısı'
    elif held and t['trend']>0 and flow>0:
        status,why='TUT','Yükselen eğilim ve alıcı baskısı'
    elif not held and all(evidence) and ratio>=2 and price>t['sma20']:
        status,why='AL','Eğilim, hacim, nakit akışı, kârlılık ve baskı olumlu'
    return dict(status=status, reason=why, positive_factors=sum(evidence), factor_count=5,
                risk='yüksek' if t['atr']/price>=.03 or status in ('SAT','UZAK DUR') else 'orta',
                gross_reward_risk=ratio, scenario_stop=stop, scenario_target=target)


class AnalysisService:
    def __init__(self, research, db=None, verify=None):
        self.data=research
        self.db=db
        self.verify=verify
        self.previous_books={}
        self.anchors={}
        self.brokers=None
        self.reentry_slippage=0.0005

    def remember_book(self,book,previous):
        symbol=book['symbol']
        if not previous or previous['source']!=book['source']:
            self.previous_books.pop(symbol,None)
            self.anchors.pop(symbol,None)
            return
        if previous['exchange_ts_ms']>=book['exchange_ts_ms']:
            return
        # Retain a sample long enough to compare fast successive updates.
        anchor=self.anchors.setdefault(symbol,previous)
        if book['exchange_ts_ms']-anchor['exchange_ts_ms']>=250:
            self.previous_books[symbol]=anchor
            self.anchors[symbol]=book

    def stable(self, symbol, book, now, age, score):
        old=self.previous_books.get(symbol)
        if not old or old['source']!=book['source'] or not 0<=now-old['exchange_ts_ms']<=age:
            return False
        if book['exchange_ts_ms']-old['exchange_ts_ms']<250:
            return False
        for side in ('asks','bids'):
            before=sum(x['quantity'] for x in old[side][:5])
            after=sum(x['quantity'] for x in book[side][:5])
            if not .25<=after/before<=4:
                return False
        imbalance=sum(x['quantity'] for x in old['bids'][:5])-sum(x['quantity'] for x in old['asks'][:5])
        return imbalance*score>0

    def evidence(self, symbol, quote, now, age):
        if not quote or not 0<=now-quote['exchange_ts_ms']<=age:
            return None
        ctx=self.data.context(symbol,quote['source'],quote['exchange_ts_ms'],age)
        if ctx and 0<=now-ctx['available_ms']<=age:
            return ctx

    def on_quote(self, quote, now, age):
        symbol=quote['symbol']
        ctx=self.evidence(symbol,quote,now,age)
        if ctx and quote['last'] not in ctx['levels']:
            return []
        if not (self.db and ctx and self.verify and self.verify(quote,ctx) is True):
            return []
        state=PositionState(self.db)
        try:
            return PositionPipeline(state,quote['source'],lambda *_:ctx).on_quote(quote,now,age)
        finally:
            state.close()

    def shortlist(self, universe, quotes, books, trades, now, age,limit=5):
        result={'up':[], 'down':[]}
        if self.verify is None:
            return result
        for symbol in sorted(set(universe)):
            q=quotes.get(symbol)
            if not self.evidence(symbol,q,now,age):
                continue
            report=self.report(symbol,quotes,books,trades,now,age)
            if not report['provider_verified'] or 'positive_factors' not in report:
                continue
            t=report['candles']
            score=report['pressure_score']
            count=report['positive_factors']
            if score>0 and count>=4 and t['trend']==1 and report['status'] in ('AL','TUT'):
                side='up'
            elif score<0 and count<=2 and t['trend']==-1:
                side='down'
            else:
                continue
            flow=report.get('broker_behavior',{})
            if flow.get('usable') and flow['forecast']!= (1 if side=='up' else -1):
                continue
            result[side].append(dict(symbol=symbol,pressure_score=score,status=report['status'],
                                     positive_factors=count))
        for side, sign in (('up',-1),('down',1)):
            result[side]=sorted(result[side],key=lambda x:(sign*x['positive_factors'],
                                sign*x['pressure_score'],x['symbol']))[:limit]
        return result

    def report(self, symbol, quotes, books, trades, now, age, snapshot=None):
        out=self.data.report(symbol,now)
        if snapshot and snapshot.get('status')=='UNVERIFIED' and snapshot.get('source')=='FORINVEST':
            elapsed=now-snapshot['exchange_ts_ms']
            if 0<=elapsed<=604800000:
                out['forinvest_snapshot']=dict(snapshot,age_ms=elapsed)
                flow=snapshot.get('active')
                if flow and 0<=now-flow['exchange_ts_ms']<=604800000 and abs(flow['exchange_ts_ms']-snapshot['exchange_ts_ms'])<=1000:
                    buy,sell=flow['buy'],flow['sell']
                    total=buy+sell
                    out['active_flow']=dict(flow,net=buy-sell,
                        imbalance_pct=round(100*(buy-sell)/total,2) if total else None,
                        source='FORINVEST',status='UNVERIFIED',signal_allowed=False)
        quote=quotes.get(symbol)
        ctx=self.evidence(symbol,quote,now,age)
        detail=self.brokers.view(symbol,quote,ctx,now) if self.brokers else None
        if detail:out['broker_behavior']=detail
        pressure=rank(quotes,books,trades,now,age,[symbol])
        rows=pressure['buy_pressure']+pressure['sell_pressure']
        held=False
        plan=None
        pending=False
        stable=bool(rows and self.stable(symbol,books[symbol],now,age,rows[0]['pressure_score']))
        out['depth_confirmed']=stable
        if self.db:
            state=PositionState(self.db)
            try:
                out['alerts']=[dict(ts=ts,state=event) for ts,event in state.db.execute(
                    'SELECT e.ts,e.state FROM position_events e JOIN positions p ON e.id=p.id WHERE p.symbol=? ORDER BY e.seq DESC LIMIT 20',(symbol,))]
                active=state.db.execute("SELECT stop,target,ts FROM positions WHERE symbol=? AND state NOT IN ('STOP','TARGET') ORDER BY id LIMIT 20",(symbol,)).fetchall()
                held=bool(active)
                out['plans']=[dict(stop=stop,target=target,updated_ms=ts) for stop,target,ts in active]
                plan=state.db.execute("SELECT ts,price,target,stop,lots,buy,sell FROM confirmed_exits WHERE symbol=?", (symbol,)).fetchone()
                # A terminal alert does not prove that the holding was sold.
                pending=any(s==symbol and (not plan or ts>plan[0])
                            for _,s,ts,_ in state.pending_review())
            finally:
                state.close()
        # A provider must independently attest all evidence, not just the last quote.
        verified=bool(ctx and stable and self.verify and self.verify(quote,ctx,out,books.get(symbol),trades.get(symbol,[]),self.previous_books[symbol]) is True)
        if verified:
            out['pressure_score']=rows[0]['pressure_score']
        if pending:
            out.update(pending_review=True, reason="Stop veya hedef sonrası gerçekleşen işlem henüz teyit edilmedi")
            return out
        if verified and plan and not held and 0<=now-plan[0]<=86400000:
            out['reentry']=monitor(symbol,quote,trades.get(symbol,[]),now,age,*plan[1:],exit_ts=plan[0],continuous=ctx['continuous'],slippage=self.reentry_slippage)
        out['provider_verified']=verified
        out.update(decide(out,quote,rows[0] if rows else None,ctx,held,verified))
        if verified and 'scenario_stop' in out:
            out.update(engine='rules', price=quote['ask'], source=quote['source'],
                       evidence_ms=quote['exchange_ts_ms'],
                       expires_ms=min(ctx['available_ms'],quote['exchange_ts_ms'],books[symbol]['exchange_ts_ms'])+age,
                       cancel_if='Veri kesintisi, seans değişimi veya alış-satış koşullarının bozulması')
        return out
