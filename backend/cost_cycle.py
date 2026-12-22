import depth
import catalog
"""Private, opt-in paper scenarios only. Never book simulated trades."""
from decimal import Decimal
from research import number
import re
import threading
import time

def D(n):
    return Decimal(str(n))


def portfolio(data):
    rows=data['rows']
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError()
    result={}
    cash=data.get('cash',0)
    if not number(cash) or not 0<=cash<=1e12:
        raise ValueError()
    for row in rows:
        code=row['code'].strip().upper()
        catalog.active(code)
        if not re.fullmatch('[A-Z0-9]{3,12}',code) or code in result:
            raise ValueError()
        qty=row['lot']
        if type(qty)!=int or not 1<=qty<=10**10:
            raise ValueError()
        for name,val in [('cost',row['cost']),('charges',row['charges']),('buy',data['buy']),('sell',data['sell'])]:
            if not number(val) or not 0<=val<=(.1 if name in ('buy','sell') else 1e15):
                raise ValueError()
        if not row['cost']>0:
            raise ValueError()
        result[code]=dict(lot=qty,cost=row['cost'],charges=row['charges'],buy=data['buy'],sell=data['sell'],
                          cash=cash if data.get('cashKnown') is True and 'cash' in data else None,budget=cash*.1/len(rows))
    return result


def wait(reason):
    return dict(status='BEKLE',reason=reason,scenarios=[])


def calculate(p,q,b,a,t,ctx,now,age,verified,pressure):
    if not verified or not all((q,b,a,t,ctx)) or not ctx.get('continuous'):
        return wait('Doğrulanmış canlı fiyat, seçilen derinlik, AKDE veya seans eksik.')
    stamp=q['exchange_ts_ms']
    if any(r['source']!=q['source'] or r['symbol']!=q['symbol'] or not 0<=now-r['exchange_ts_ms']<=age
           or abs(stamp-r['exchange_ts_ms'])>min(age,1500) for r in (q,b,a)):
        return wait('Akışlar eşzamanlı değil.')
    bid,ask=q['bid'],q['ask']
    levels=ctx['levels']
    if (len(b['bids'])!=depth.required() or len(b['asks'])!=depth.required() or bid!=b['bids'][0]['price'] or ask!=b['asks'][0]['price']
        or not 0<bid<ask or ask-bid>bid*.003 or not bid<=q['last']<=ask or bid not in levels or ask not in levels):
        return wait('Kademe, makas veya işlem fiyatı tutarsız.')
    atr=t['atr']
    sellers=sum(x<0 for _,x in a['net'])
    buyers=sum(x>0 for _,x in a['net'])
    if (pressure>=0 or sellers<=buyers or not buyers or t['trend']<0 or t['volume_ratio']<.8 or
        not 0<atr<=bid*.07 or abs(bid-t['resistance'])>.35*atr or t['failed_breakout']):
        return wait('Direnç, hacim, risk veya kurum dağılımı koşulları uyuşmuyor.')
    # Use the least favourable fill in each band and an extra slippage allowance.
    i=levels.index(bid)
    lower=max(t['support'],bid-atr)
    candidates=[x for x in levels[:i] if lower<=x<=bid-.55*atr]
    if i<2 or len(candidates)<2 or levels[i-1]<=candidates[-1]:
        return wait('Destek üzerinde uygun geri alım aralığı yok.')
    qty=p['lot']
    volume_cap=int(q['volume']*.001)
    sold=min(qty//5,volume_cap,int(b['bids'][0]['quantity']*.05),int(b['asks'][0]['quantity']*.05))
    if sold<1:
        return wait('Güvenli işlem boyutu bir lotun altında.')
    sale=D(levels[i-1])*(1-D(p['sell']))*D('.9995')
    unit=D(candidates[-1])*(1+D(p['buy']))*D('1.0005')
    proceeds=sale*sold
    savings=proceeds-unit*sold
    if savings<=D('.002')*proceeds:
        return wait('Masraflardan sonra yeterli alan yok.')
    adverse=D(ask+atr)*(1+D(p['buy']))*D('1.0005')
    shortfall=max(0,sold-int(proceeds/adverse))
    basis=D(qty)*D(p['cost'])+D(p['charges'])
    scenarios=[]
    for extra in (0,p['budget']):
        count=min(int((proceeds+D(extra))/unit),volume_cap,int(b['asks'][0]['quantity']*.05),sold+qty//20)
        if count<sold or scenarios and count<=scenarios[-1]['buy_lots']:
            continue
        delta=unit*count-proceeds
        new=(basis+delta)/(qty-sold+count)
        if new>=basis/qty:
            continue
        scenarios.append(dict(sell_lots=sold,buy_lots=count,gain_lots=count-sold,
                              extra=float(max(0,delta)),remaining=float(max(0,-delta)),effective_cost=float(new),
                              accounting_cost=float((basis*(qty-sold)/qty+unit*count)/(qty-sold+count)),
                              realized_net=float(proceeds-basis*sold/qty),sale_proceeds=float(proceeds),new_lots=qty-sold+count,advantage=float(savings)))
    if not scenarios or scenarios[0]['extra']>0:
        return wait('Ek nakitsiz net maliyet avantajı yok.')
    return dict(status='İZLE',source=q['source'],timestamp=stamp,expires=min(x['exchange_ts_ms'] for x in (q,b,a))+age,
                reason='Direnç yakınında satış baskısı. Geri alım için destekte dönüş ve yeni veri teyidi gerekir.',
                sell=[levels[i-1],bid],buy=candidates[-2:],missed=shortfall,
                recovery_gap=float(adverse*sold-proceeds),scenarios=scenarios)


class Monitor:
    def __init__(self):
        self.rows={}
        self.stops={}
        self.pending={}
        self.ticks=3
        self.until=0
        self.latest={}
        self.sent={}
        self.slots=threading.BoundedSemaphore(4)

    def set(self,rows,now):
        self.stops={k:v for k,v in self.stops.items() if k in rows}
        self.pending={k:v for k,v in self.pending.items() if k in rows and self.rows.get(k)==rows[k]}
        self.rows=rows
        self.latest={}
        self.until=253402300799000

    def risk(self,symbol,q,ctx,defensive=False):
        from position_monitor import monitor
        old=self.stops.get(symbol)
        price=q['last']
        levels=ctx['levels']
        if not old:
            stop=max(x for x in levels if x<=price-ctx['atr']*ctx['multiplier'])
            target=min(x for x in levels if x>=price+4*ctx['atr'])
            old=dict(stop=stop,high_water=price,target=target)
        if old.get('state') in ('STOP','TARGET'):
            return old
        factor=ctx['multiplier']*(.9 if defensive else 1)
        r=monitor(price,old['stop'],old['high_water'],ctx['atr'],factor,old['target'],levels,
                  continuous=True,fresh=True,warning_ticks=self.ticks)
        if r['state']=='DATA_UNAVAILABLE':raise ValueError()
        r.update(previous=old['stop'],target=old['target'],stop=float(r['stop']),high_water=float(r['high_water']))
        if defensive:r['broker_guard']=True
        self.stops[symbol]=r
        return r

    def follow(self,symbol,result,q,b,a,t,ctx,score,now,age):
        old=self.pending.get(symbol)
        stamp=q['exchange_ts_ms']
        if old and (stamp-old['timestamp']>3600000 or old['source']!=q['source'] or ctx['session']!=old['session']):
            self.pending.pop(symbol)
            old=None
        fresh=all(0<=now-x['exchange_ts_ms']<=age and x['source']==q['source'] and
                  abs(stamp-x['exchange_ts_ms'])<=min(age,1500) for x in (q,b,a))
        if not fresh or not q['bid']<q['ask'] or b['asks'][0]['price']!=q['ask'] or b['bids'][0]['price']!=q['bid']:
            return wait('Eski veya çelişkili akış. Önceki senaryo geçersiz.')
        result.update(timestamp=stamp,expires=min(x['exchange_ts_ms'] for x in (q,b,a))+age,source=q['source'],
                      price=q['last'],trend=t['trend'],support=t['support'],resistance=t['resistance'])
        if old and not result['scenarios']:
            buyers=sum(v>0 for _,v in a['net'])
            sellers=sum(v<0 for _,v in a['net'])
            if (old['buy'][0]<=q['ask']<=old['buy'][1] and score>0 and buyers>sellers>0 and
                q['volume']>0 and t['trend']>=0 and q['ask']-q['bid']<=q['bid']*.003 and
                b['asks'][0]['quantity']*.05>=old['scenarios'][0]['buy_lots']):
                result.update(status='YENİDEN ALIM İZLE',reason='Satış gerçekleştiyse dönüş bölgesinde alıcı teyidi var. Önceki satış fikri sona erdi.',
                              buy=old['buy'],sell=old['sell'],missed=old['missed'],scenarios=old['scenarios'][:1])
            elif not old.get('cancelled'):
                old['cancelled']=True
                result.update(status='İPTAL',reason='Önceki satış fikri iptal. Alım güçlendi veya koşullar bozuldu. Bekleyin.')
        elif result['scenarios']:
            self.pending[symbol]=dict(result,session=ctx['session'])
        return result
    def update(self,symbol,analysis,quotes,books,trades,brokers,now,age,send=None):
        if now>=self.until:
            self.rows.clear()
            self.latest.clear()
            self.pending.clear()
            self.stops.clear()
        if symbol not in self.rows:return
        result=wait('Doğrulanmış canlı fiyat, seçilen derinlik ve AKDE bekleniyor.')
        risk=None
        flow=None
        q,b,a=quotes.get(symbol),books.get(symbol),brokers.get(symbol)
        try:
            ctx=analysis.evidence(symbol,q,now,age)
            if ctx and analysis.verify and analysis.verify(q,ctx) is True:
                engine=getattr(analysis,'brokers',None)
                if engine and a:
                    candidate=engine.view(symbol,q,ctx,now)
                    if isinstance(candidate,dict) and candidate['ts']==a['exchange_ts_ms']:
                        flow=candidate
                defensive=bool(flow and flow['usable'] and flow['forecast']<0 and
                               flow['leaders'][0]['turn'] and flow['leaders'][0]['net']<0)
                risk=self.risk(symbol,q,ctx,defensive)
                if b and a and risk['state'] not in ('STOP','NEAR_STOP','TARGET'):
                    report=analysis.report(symbol,quotes,books,trades,now,age)
                    verified=report['provider_verified'] and analysis.verify(q,ctx,b,a,'cost_cycle') is True
                    t=report.get('candles')
                    if verified and t and report.get('status')!='UZAK DUR' and not report.get('pending_review'):
                        score=report.get('pressure_score',0)
                        result=calculate(self.rows[symbol],q,b,a,t,ctx,now,age,True,score)
                        if flow and flow['usable'] and flow['forecast']>0 and result['scenarios']:
                            result=wait('Kurumların geçmiş yön örüntüsü satış fikriyle çelişiyor.')
                        result=self.follow(symbol,result,q,b,a,t,ctx,score,now,age)
                        if flow and flow['usable'] and flow['forecast']<0 and result['status']=='YENİDEN ALIM İZLE':
                            result=wait('Kurumların geçmiş yön örüntüsü geri alımla çelişiyor.')
                        if result.get('expires',0)>now and send and not callable(send) and len(a['net'])>=3:
                            flags=[]
                            if t['volume_ratio']>=2:flags.append('Son tamamlanmış mumda yüksek hacim')
                            if abs(score)>=70:flags.append('Güçlü işlem ve derinlik baskısı')
                            if len(a['net'])>=3 and abs(a['net'][0][1])>0 and abs(a['net'][0][1])>=.45*sum(abs(x[1]) for x in a['net']):
                                flags.append('Kurum yoğunlaşması')
                            if flags:
                                text=symbol+' · '+str(q['last'])+' TL · '+', '.join(flags)+'. Risk artabilir, işlem teyidi bekleyin. '+time.strftime('%H:%M:%S TSİ',time.gmtime(q['exchange_ts_ms']/1000+10800))
                                send.enqueue(symbol+':flow:'+str(flags),text,result['expires'],now,2,symbol,result['status'])
                        if result.get('buy') and result['buy'][0]<=risk['stop']:
                            result=wait('Geri alım bölgesi stopla çakışıyor.')
                            self.pending.pop(symbol,None)
        except Exception:
            result=wait('Veri tutarsız veya doğrulanamadı.')
        if risk:
            result.update(risk=risk,price=q['last'],timestamp=q['exchange_ts_ms'],source=q['source'])
            result.setdefault('expires',q['exchange_ts_ms']+age)
            state=risk['state']
            if state in ('STOP','TARGET','NEAR_STOP'):
                self.pending.pop(symbol,None)
                result.update(status=state,reason={'STOP':'Kritik stop ihlali. Gerçekleşme fiyatı garanti edilmez.',
                    'TARGET':'Hedefe ulaşıldı. Kâr almayı değerlendirin.',
                    'NEAR_STOP':'Stopa yaklaşıldı. Riski gözden geçirin.'}[state])
            elif risk['stop']>risk['previous']:
                result['reason']=f"Stop {risk['previous']} → {risk['stop']}. ATR ve yeni zirve. "+result['reason']
            if flow:
                lead=flow['leaders'][0]
                result['broker_context']=dict(code=lead['code'],net=lead['net'],ts=flow['ts'],expires=flow['expires'])
                if risk.get('broker_guard'):
                    result['reason']+=' Kurum satışa döndü. ATR çarpanı %10 azaltıldı.'
                if lead['turn'] and send and not callable(send) and state not in ('STOP','NEAR_STOP','TARGET'):
                    ts=flow['ts']
                    message=(f"{symbol} {q['last']} TL · {lead['code']} yön değiştirdi, net {lead['net']:+g} lot. "
                             f"Risk değişebilir. {time.strftime('%H:%M:%S',time.gmtime(ts/1000+10800))} TSİ. İşlem teyidi bekleyin.")
                    send.enqueue(f"broker:{symbol}:{ts}",message,min(result['expires'],flow['expires']),now,1,symbol,result['status'])
        self.latest[symbol]=result
        event=result['status']
        if event=='BEKLE':
            if not risk or risk['stop']<=risk['previous']:return
            event='STOP GÜNCEL'
        key=(symbol,event)
        if send and not callable(send):
            clock=lambda ts:time.strftime('%H:%M:%S',time.gmtime(ts/1000+10800))
            text=f"{symbol} {event} · {result['price']} TL. {result['reason']} Stop {risk['stop']}. {clock(result['timestamp'])}–{clock(result['expires'])} TSİ."
            if result.get('buy'):text+=f" {result['sell']} → {result['buy']} TL. {result['missed']} lot riski."
            key=f"{symbol}:{event}:{risk['stop']}"
            send.enqueue(key,text,result['expires'],now,0 if event in ('STOP','NEAR_STOP') else 1,symbol,result['status'])
            return
        if not send or now-self.sent.get(key,-600000)<600000 or not self.slots.acquire(False):return
        self.sent[key]=now
        generation=self.rows
        def deliver():
            try:
                for delay in (0,.4,1):
                    if delay:time.sleep(delay)
                    current=self.latest.get(symbol)
                    if self.rows is not generation or not current or current['status']!=result['status'] or time.time()*1000>=min(current.get('expires',0),self.until):return
                    try:
                        zone=f" {current['sell']} → {current['buy']} TL. Yükselişte {current['missed']} lot eksilebilir." if current.get('buy') else ''
                        clock=lambda ts:time.strftime('%H:%M:%S',time.gmtime(ts/1000+10800))
                        send(f"{symbol} {event} · {current['price']} TL. {current['reason']}{zone} Stop {current['risk']['stop']}. {clock(current['timestamp'])}–{clock(current['expires'])} TSİ.")
                        return
                    except Exception:
                        continue
                self.sent.pop(key,None)
            finally:
                self.slots.release()
        threading.Thread(target=deliver,daemon=True).start()
