"""Read-only Android market observation. No exchange time or live status inferred."""
from decimal import Decimal
import re
import time
import depth
import feed


class Rotation:
    """Weighted round robin, including an unconditional full-universe slot."""
    def __init__(self, symbols):
        self.all = tuple(dict.fromkeys(symbols))
        if not self.all or any(not re.fullmatch('[A-Z0-9]{2,12}', s) for s in self.all):
            raise ValueError('Evren geçersiz')
        self.cursor = [0, 0, 0]
        self.turn = 0

    def next(self, holdings, alerts):
        critical = [s for s in self.all if s in holdings and
                    alerts.get(s, {}).get('status') in ('NEAR_STOP','STOP')]
        portfolio = [s for s in self.all if s in holdings and s not in critical]
        groups = (critical, portfolio, self.all)
        while True:
            index = (0,1,0,2)[self.turn % 4]
            self.turn += 1
            group = groups[index]
            if group:
                symbol = group[self.cursor[index] % len(group)]
                self.cursor[index] += 1
                return symbol


def number(text, integer=False):
    # Explicit Turkish format only. Never infer scale or parse rounded K/M values.
    if not isinstance(text,str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,14})'+
            ('' if integer else r',[0-9]{2,4}'),text):
        raise ValueError('Sayı biçimi')
    return int(text) if integer else float(Decimal(text.replace(',','.')))


def decode(symbol, fields, now, age):
    """Internal mapping of visible cells, pinned by a reviewed app layout.
    The caller must provide a genuine exchange timestamp, not capture time.
    """
    if (fields['symbol'] != symbol or fields['market']!='BIST' or
            fields['currency']!='TRY' or fields['session']!='OPEN' or
            fields['mode']!='LIVE' or type(fields['exchange_ts_ms']) is not int or
            not 0 <= now-fields['exchange_ts_ms'] < age):
        raise ValueError('Kod, seans veya zaman doğrulanmadı')
    quote = {k:number(fields[k],k=='volume') for k in ('last','bid','ask','volume')}
    if not 0 < quote['bid'] <= quote['last'] <= quote['ask'] or quote['bid']==quote['ask']:
        raise ValueError('Fiyat uyuşmazlığı')
    out = {'quote':quote}
    if 'levels' in fields:
        levels = fields['levels']
        if len(levels)!=depth.required():
            raise ValueError('Eksik derinlik')
        book = {'bids':[], 'asks':[]}
        for size,bid,ask,qty in levels:
            for side,price,amount,sign in [('bids',bid,size,-1),('asks',ask,qty,1)]:
                p,q = number(price),number(amount,True)
                rows = book[side]
                if min(p,q)<=0 or (rows and sign*(p-rows[-1]['price'])<=0):
                    raise ValueError('Kademe sırası')
                rows.append(dict(price=p,quantity=q))
        if any(book[k][0]['price']!=quote[k[:-1]] for k in book):
            raise ValueError('En iyi kademe uyuşmuyor')
        out['order-book']=book
    for key in ('akd','akde'):
        if key in fields:
            entries=[]
            seen=set()
            for broker,buy,sell in fields[key]:
                if not re.fullmatch('[A-Z0-9._-]{1,32}',broker) or broker in seen:
                    raise ValueError('Kurum')
                seen.add(broker)
                entries.append([broker,number(buy,True),number(sell,True)])
            if not entries or len(entries)>500:
                raise ValueError('Kurum sayısı')
            out[key]=dict(entries=entries)
    if 'trade' in fields:
        code,price,qty,side=fields['trade']
        if (not re.fullmatch('[A-Za-z0-9._-]{1,64}',code) or side not in ('BUY','SELL','UNKNOWN')
                or min(number(price),number(qty,True))<=0):
            raise ValueError('İşlem')
        out['trade']=dict(execution_id=code,price=number(price),quantity=number(qty,True),aggressor_side=side)
    return out


class ScreenGate:
    """Use server.accept_record only after independent licensed confirmation."""
    def __init__(self, source, reference_source, reference, accept, age):
        if not source or not reference_source or source==reference_source or not 0<age<=5000:
            raise ValueError('Kaynak')
        self.source,self.other=source,reference_source
        self.reference,self.accept,self.age=reference,accept,age
        self.last={}

    def submit(self,symbol,fields,*,before_publish=None):
        now=time.time_ns()//1000000
        stamp=fields['exchange_ts_ms']
        parts=decode(symbol,fields,now,self.age)
        if stamp<=self.last.get(symbol,0):
            raise ValueError('Eski veya tekrarlı kayıt')
        pending=[]
        for kind,part in parts.items():
            if kind=='akd':  # daily aggregate must never enter the instantaneous stream
                continue
            ref=self.reference(symbol,kind)
            data=dict(part,source=self.source,exchange_ts_ms=stamp,symbol=symbol,status='LIVE',reference=ref)
            if (not isinstance(ref,dict) or ref.get('exchange_ts_ms')!=stamp or
                    not (feed.corroborate(data,ref,self.other,now,self.age) if kind=='quote'
                         else feed.compare_stream(kind,data,self.other,now,self.age))):
                raise ValueError('Bağımsız teyit yok')
            pending.append(('/internal/v1/'+kind,data))
        # Publish the quote last so its stop calculation sees the new book.
        for index,event in enumerate(pending[1:]+pending[:1]):
            # A reference lookup or earlier delivery can outlive the session.
            if before_publish is not None:
                before_publish()
            if not 0<=time.time_ns()//1000000-stamp<self.age:
                if index==0:
                    raise ValueError('Veri eskidi')
                raise ConnectionError('Kısmi teslim sırasında veri eskidi')
            try:
                self.accept(event)
            except (KeyError,TypeError,ValueError,OverflowError) as exc:
                if index:
                    raise ConnectionError('Kısmi kayıt reddedildi') from exc
                raise
        self.last[symbol]=stamp


def cells(root, package, layout):
    """Only explicit, unique visible resource IDs from a single reviewed screen."""
    values={}
    for element in root.iter('node'):
        a=element.attrib
        if a.get('package')!=package or a.get('password')=='true':
            raise ValueError('Uygulama veya oturum değişti')
        rid=a.get('resource-id','')
        if rid:
            values.setdefault(rid,[]).append(a.get('text','').strip())
    def read(key):
        if isinstance(key,list):
            return [read(k) for k in key]
        (value,)=values.get(package+':id/'+key,[])
        if not value:
            raise ValueError('Eksik hücre')
        return value
    fields={name:read(key) for name,key in layout.items()}
    if not re.fullmatch('[0-9]{13}',fields['exchange_ts_ms']):
        raise ValueError('Borsa zamanı yok')
    fields['exchange_ts_ms']=int(fields['exchange_ts_ms'])
    return fields


def monitor(driver, gate, holdings, stop, invalidate, report):
    """Dedicated observer, never substitute UI capture time for exchange time."""
    delay=1
    rotation=None
    visits={}

    def catalog():
        universe,mode=feed.universe(time.time_ns()//1000000)
        if mode!='verified_catalog' or not universe:
            raise ValueError('Doğrulanmış evren gerekli')
        return tuple(universe)

    def before_publish():
        nonlocal until
        if time.monotonic()>=until:
            try:
                current=catalog()
            except ValueError as exc:
                raise ConnectionError('Katalog doğrulanamadı') from exc
            if current!=universe:
                raise ConnectionError('İzleme listesi değişti')
            until=time.monotonic()+30
        if stop.is_set():
            raise InterruptedError('İzleme durduruldu')

    while not stop.is_set():
        try:
            universe=catalog()
            if rotation is None or universe!=rotation.all:
                rotation=Rotation(universe)
                visits.clear()
            driver.connect()
            until=time.monotonic()+30
            while not stop.is_set():
                # Refresh membership independently of the application session.
                if time.monotonic()>=until:
                    if catalog()!=universe:
                        invalidate()
                        break
                    until=time.monotonic()+30
                start=time.monotonic()
                symbol=rotation.next(*holdings())
                try:
                    fields=driver.read(symbol)
                    if stop.is_set():
                        return
                except (KeyError,TypeError,ValueError,OverflowError):
                    report('REJECTED',time.monotonic()-start)
                    stop.wait(.1)
                    continue
                if time.monotonic()>=until:
                    if catalog()!=universe:
                        invalidate()
                        break
                    until=time.monotonic()+30
                try:
                    gate.submit(symbol,fields,before_publish=before_publish)
                except (KeyError,TypeError,ValueError,OverflowError):
                    report('REJECTED',time.monotonic()-start)
                    stop.wait(.1)
                    continue
                finished=time.monotonic()
                report('CONFIRMED',finished-start)
                if symbol in visits:
                    report('CONFIRMED_REVISIT',finished-visits[symbol])
                visits[symbol]=finished
                delay=1
        except PermissionError:
            invalidate()
            report('SESSION_REQUIRED',0)
            return
        except (OSError,ValueError):
            invalidate()
            if stop.is_set():
                return
            report('DISCONNECTED',0)
            stop.wait(delay)
            delay=min(60,delay*2)
        finally:
            driver.close()


def run_gateway(driver, reference_source, reference, stop, report):
    """Opt in from a dedicated gateway process only. Never run beside another primary."""
    import os
    import server
    if os.getenv('BIST_FEED_SOURCE')!='ANDROID_SCREEN' or os.getenv('BIST_DYNAMIC_CATALOG')!='verified':
        raise PermissionError('Doğrulanmış katalog ve ayrı Android ağ geçidi gerekli')

    def priority():
        with server._lock:
            return set(server._cost.rows),server._cost.latest.copy()

    def accept(event):
        if server.accept_record(event) is None:
            raise ValueError('Desteklenmeyen kayıt')

    gate=ScreenGate('ANDROID_SCREEN',reference_source,reference,accept,server.MAX_AGE_MS)
    try:
        monitor(driver,gate,priority,stop,server.invalidate_stream,report)
    finally:
        server.invalidate_stream()
