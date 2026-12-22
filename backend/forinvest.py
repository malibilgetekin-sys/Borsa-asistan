"""Read-only ForInvest research adapter. No order tools or credential discovery."""
import calendar
import json
import os
import re
import time
from datetime import datetime
from http.client import HTTPSConnection
from pathlib import Path
from zoneinfo import ZoneInfo
from research import require, number, word

IST = ZoneInfo('Europe/Istanbul')
CODE = re.compile(r'[A-Z0-9.]{2,20}')


def stamp(text):
    dt=datetime.fromisoformat(text.replace('Z','+00:00'))
    require(dt.tzinfo is not None)
    return int(dt.timestamp()*1000)


def kap(items,now):
    return headlines(items,now,'KAP')


def headlines(items,now,channel):
    require(channel in ('KAP','FRKS'))
    require(isinstance(items,list))
    unique={}
    for item in items:
        ref=item['ref']
        if not ref.startswith(channel+'|'):
            continue
        ts=stamp(item['publishDate'])
        title=' '.join(item['header'].split())
        if not 0<ts<=now or not word(title,250) or not word(ref):
            continue
        if not isinstance(item.get('relatedStock'),list): continue
        for code in item['relatedStock']:
            if CODE.fullmatch(code):
                row=dict(kind='KAP' if channel=='KAP' else 'NEWS',symbol=code,source='FORINVEST',event_id=ref,title=title,available_ms=ts)
                require(unique.setdefault((code,ref),row)==row)
    return sorted(unique.values(),key=lambda x:x['available_ms'])


def market_snapshot(items, now):
    """ForInvest marketData projections have no proof of an undelayed stream."""
    require(isinstance(items,list) and len(items)<=10000)
    result={}
    for item in items:
        symbol=item['Code']
        ts=stamp(item['DateTime'])
        value=item['Last']
        volume=item['TotalVolume']
        require(CODE.fullmatch(symbol) and symbol not in result and 0<ts<=now)
        require(number(value) and value>0 and number(volume) and volume>=0)
        if now-ts<=7*86400000:
            result[symbol]=dict(source='FORINVEST',status='UNVERIFIED',exchange_ts_ms=ts,
                                last=value,volume=volume)
    return result


def custody(data,symbol,observed):
    fields=data['_fields']
    require(isinstance(fields,list) and len(fields)==len(set(fields)))
    amount=fields.index('amount')
    days=[]
    for date,info in data[symbol].items():
        t=stamp(date)
        require(0<t<=observed and info['brokers'])
        rows=[]
        for broker,values in info['brokers'].items():
            require(word(broker) and isinstance(values,list) and len(values)==len(fields))
            value=values[amount]
            require(number(value) and value>=0)
            rows.append([broker,value])
        days.append([t,sorted(rows)])
    return dict(kind='custody',symbol=symbol,source='FORINVEST',available_ms=observed,days=sorted(days))


def lines(rows):
    result={}
    for line in rows:
        label,sep,raw=line.partition('=')
        if not sep:
            continue
        key=' '.join(label.split()).replace('İ','i').casefold().replace('ı','i')
        numeric=raw.strip().split(' (',1)[0]
        if re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?',numeric):
            value=float(numeric)
            if key in result and result[key]!=value:
                result[key]=None
            else:
                result[key]=value
    return result


def financial(data,symbol,observed,metadata):
    """Require confirmed reporting units, sector and cumulative calendar-year scope."""
    meta=metadata[symbol]
    require(meta['currency']=='TRY' and type(meta['unit']) is int and meta['unit'] in (1,1000,1000000) and meta['calendar_ytd'] is True)
    require(word(meta['sector']))
    sections=[data[k][symbol] for k in ('balance','income','cashFlow')]
    def date(period):
        y,m=map(int,period.split('-'))
        require(m in (3,6,9,12))
        return datetime(y,m,calendar.monthrange(y,m)[1],tzinfo=IST)
    periods=[max(x['periods'],key=date) for x in sections]
    require(len(set(periods))==1)
    end=date(periods[0])
    b,i,c=[lines(x['statements'][periods[0]]) for x in sections]
    equity=b.get('toplam özkaynaklar')
    if equity is None:
        equity=b['toplam kaynaklar']-b['toplam yükümlülükler']
    debts=[b[k.replace('ı','i')] for k in ('kısa vadeli borçlanmalar','uzun vadeli borçlanmaların kısa vadeli kısımları','uzun vadeli borçlanmalar')]
    require(all(number(v) and v>=0 for v in debts))
    published=meta.get('published_ms',observed)
    require(type(published) is int and int(end.timestamp()*1000)<=published<=observed)
    result=dict(symbol=symbol,source='FORINVEST',available_ms=observed,kind='financial',
                published_ms=published, source_unit=meta['unit'],
                inflation_adjusted=meta.get('inflation_adjusted'),sector_type=meta.get('sector_type','other'),
                sector=meta['sector'],currency='TRY',period_ms=int(end.timestamp()*1000),months=end.month,
                revenue=i['hasilat'],income=i['dönem kari/zarari'],equity=equity,
                debt=sum(debts),cash=b['nakit ve nakit benzerleri'],
                operating_cash=c['işletme faaliyetlerinden nakit akişlari'],
                capex=abs(c['maddi ve maddi olmayan duran varliklarin alimindan kaynaklanan nakit çikişlari']))

    for key in ('revenue','income','equity','debt','cash','operating_cash','capex'):
        result[key]*=meta['unit']
        require(number(result[key]))
    if 'published_ms' not in meta:
        result.pop('published_ms')
    return result


def raw_record(record,symbol,meta):
    require(record['source']=='FORINVEST' and CODE.fullmatch(symbol))
    data=record['data']
    if record['kind']=='takas':
        return custody(data,symbol,record['observed_ms'])
    require(record['kind']=='financial')
    return financial(data,symbol,record['observed_ms'],meta)


class QuotaExceeded(ValueError):
    def __init__(self,seconds):
        super().__init__('MCP rate limited')
        self.seconds=seconds


class Client:
    def __init__(self,token):
        self.token=token
        self.session=None
        self.seq=0
        self.quota={}
        self.request('initialize',dict(protocolVersion='2025-03-26',capabilities={},
                                      clientInfo=dict(name='bist-research',version='2.0')))
        self.request('notifications/initialized',None)

    def request(self,method,params):
        self.seq+=1
        payload=dict(jsonrpc='2.0',method=method)
        if params is not None:
            payload.update(id=self.seq,params=params)
        headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json',
                 'Accept':'application/json, text/event-stream','MCP-Protocol-Version':'2025-03-26'}
        if self.session:
            headers['Mcp-Session-Id']=self.session
        conn=HTTPSConnection('mcp.forinvest.com',timeout=30)
        try:
            conn.request('POST','/mcp',json.dumps(payload),headers)
            r=conn.getresponse()
            self.quota={}
            for header in ('Retry-After','X-RateLimit-Limit','X-RateLimit-Remaining','X-RateLimit-Reset'):
                raw=r.getheader(header)
                if isinstance(raw,str) and re.fullmatch('[0-9]{1,12}',raw):
                    self.quota[header]=int(raw)
            if r.status==429:raise QuotaExceeded(self.quota.get('Retry-After'))
            require(200<=r.status<300)
            self.session=r.getheader('Mcp-Session-Id') or self.session
            if params is None:
                return
            limit=8*1024*1024
            if 'text/event-stream' in (r.getheader('Content-Type') or ''):
                while limit>0:
                    line=r.readline(limit+1)
                    require(line and len(line)<=limit)
                    limit-=len(line)
                    if line.startswith(b'data:'):
                        obj=json.loads(line[5:])
                        if obj.get('id')==self.seq:
                            break
                else:
                    raise ValueError('response limit')
            else:
                raw=r.read(limit+1)
                require(len(raw)<=limit)
                obj=json.loads(raw)
            require(obj.get('id')==self.seq and 'error' not in obj and not obj['result'].get('isError'))
            return obj['result']
        finally:
            conn.close()

    def inventory(self):
        """Read MCP schemas without invoking any advertised tools."""
        cursor=None
        seen=set()
        tools={}
        for page in range(32):
            response=self.request('tools/list',{} if cursor is None else dict(cursor=cursor))
            require(isinstance(response.get('tools'),list))
            for spec in response['tools']:
                name=spec['name']
                require(isinstance(name,str) and 0<len(name)<=128 and name not in tools)
                fields=spec['inputSchema'].get('properties',{})
                require(isinstance(fields,dict) and len(fields)<=256)
                tools[name]={key:{k:v for k,v in rule.items() if k in
                    ('type','minimum','maximum','minItems','maxItems','maxLength')}
                    for key,rule in fields.items() if isinstance(rule,dict)}
            cursor=response.get('nextCursor')
            if cursor is None:return tools
            require(isinstance(cursor,str) and 0<len(cursor)<=4096 and cursor not in seen)
            seen.add(cursor)
        raise ValueError('incomplete tool inventory')

    def read(self,name,**arguments):
        require(name in ('news','financialStatements','brokerActivity','marketData','supplyDemandLastMinutes'))
        value=self.request('tools/call',dict(name=name,arguments=arguments))['structuredContent']
        return value.get('result',value)


class Collector:
    """Consume existing cache read-only or use a separately authorized MCP session."""
    def __init__(self):
        self.offset=0
        self.seen={}
        self.status={'errors':0,'accepted':0,'last_cycle_ms':None,'universe':0}

    def cycle(self,symbols,accept,now):
        require(symbols)
        meta_path=os.getenv('FI_METADATA')
        try:
            meta=json.loads(Path(meta_path).read_text()) if meta_path else {}
        except (OSError,ValueError):
            meta={}
            self.status['errors']+=1
        folder=os.getenv('FI_CACHE')
        token_path=os.getenv('FI_TOKEN_FILE')
        require(bool(folder)!=bool(token_path))
        client=Client(json.loads(Path(token_path).read_text())['access_token']) if token_path else None
        count=min(len(symbols),int(os.getenv('FI_BATCH','5')))
        require(1<=count<=(576 if client else 10000))
        batch=(symbols+symbols)[self.offset:self.offset+count]
        self.status['universe']=len(symbols)
        def emit(row):
            accept(('/internal/v1/research',row))
            self.status['accepted']+=1
        try:
            if client:
                items=client.read('news',mode='general',source='KAP',last=50)
            else:
                file=Path(folder)/'kap.json'
                items=json.loads(file.read_text()) if file.exists() else []
            for item in kap(items,now):
                if item['symbol'] in symbols:
                    emit(item)
        except Exception:
            self.status['errors']+=1
        if os.getenv('FI_NEWS_CHANNEL')=='FRKS':
            try:
                items = (client.read('news',mode='general',source='FRKS',last=50) if client
                         else json.loads((Path(folder)/'frks.json').read_text()))
                for item in headlines(items,now,'FRKS'):
                    if item['symbol'] in symbols:
                        emit(item)
            except Exception:
                self.status['errors']+=1
        for symbol in batch:
            for kind in ('financial','takas'):
                try:
                    if client:
                        if kind=='financial':
                            data=client.read('financialStatements',type='all',codes=[symbol],limit=1)
                        else:
                            data=client.read('brokerActivity',mode='last',codes=[symbol],last=20,sortby='Amount',limit=10)
                        record=dict(source='FORINVEST',observed_ms=int(time.time()*1000),kind=kind,data=data)
                    else:
                        path=Path(folder)/(symbol+'.'+kind+'.json')
                        if not path.is_file():
                            self.status['errors']+=1
                            continue
                        version=path.stat().st_mtime_ns
                        if self.seen.get(path)==version:
                            continue
                        record=json.loads(path.read_text())
                        require(record['kind']==kind)
                    emit(raw_record(record,symbol,meta))
                    if not client:
                        self.seen[path]=version
                except Exception:
                    self.status['errors']+=1
        self.offset=(self.offset+count)%len(symbols)
        self.status['last_cycle_ms']=int(time.time()*1000)

    def run(self,stop,catalog,accept):
        while not stop.is_set():
            try:
                now=int(time.time()*1000)
                self.cycle(catalog(now)[0],accept,now)
            except Exception:
                self.status['errors']+=1
            try:
                delay=max(30,int(os.getenv('FI_INTERVAL','120')))
            except ValueError:
                delay=120
                self.status['errors']+=1
            stop.wait(delay)


def paired(market, flow, fields, now):
    """One reviewed flow interval per code. No inference from institution/custody data."""
    quotes=market_snapshot(market,now)
    require(isinstance(flow,list) and len(flow)<=10000)
    keys=[fields[k] for k in ('symbol','timestamp','buy','sell')]
    require(all(word(k) for k in keys) and len(set(keys))==4)
    unit=fields['unit']
    minutes=fields['minutes']
    require(unit in ('TRY','LOT') and type(minutes) is int and 1<=minutes<=1440)
    seen=set()
    for row in flow:
        code,date,buy,sell=(row[k] for k in keys)
        ts=stamp(date)
        require(code not in seen and CODE.fullmatch(code) and 0<ts<=now)
        seen.add(code)
        require(number(buy) and number(sell) and min(buy,sell)>=0)
        q=quotes.get(code)
        if q and abs(q['exchange_ts_ms']-ts)<=1000:
            q['active']=dict(buy=buy,sell=sell,unit=unit,minutes=minutes,exchange_ts_ms=ts)
    return quotes


def measure(client,symbols,profile):
    """Explicitly opted-in two-call sample. Bind argument names from reviewed tools/list."""
    require(isinstance(symbols,list) and 1<=len(symbols)<=10000 and len(set(symbols))==len(symbols) and all(CODE.fullmatch(x) for x in symbols))
    inventory=client.inventory()
    requests=[]
    for name in ('marketData','supplyDemandLastMinutes'):
        schema=inventory[name]
        spec=profile[name]
        key=spec['symbol_argument']
        args=dict(spec['arguments'])
        require(key not in args and set(args)<=set(schema))
        field=schema[key]
        if field.get('type')=='array':
            require(field.get('minItems',1)<=len(symbols)<=field.get('maxItems',len(symbols)))
            args[key]=list(symbols)
        else:
            require(field.get('type')=='string' and len(symbols)==1)
            args[key]=symbols[0]
        requests.append((name,args,field.get("maxItems")))
    results=[]
    metrics={}
    for name,args,declared in requests:
        start=time.monotonic()
        rows=client.read(name,**args)
        elapsed=round((time.monotonic()-start)*1000,2)
        require(isinstance(rows,list) and len(rows)<=len(symbols))
        key='Code' if name=='marketData' else profile['fields']['symbol']
        require(all(row[key] in symbols for row in rows))
        results.append(rows)
        metrics[name]=dict(request_ms=elapsed,returned=len(rows),
                           advertised_max_items=declared if type(declared) is int else None,
                           rate_headers=client.quota.copy() if isinstance(client.quota,dict) else {})
    now=time.time_ns()//1000000
    snapshots=paired(*results,profile['fields'],now)
    metrics.update(requested=len(symbols),matched=sum('active' in v for v in snapshots.values()),
                   oldest_quote_ms=max((now-v['exchange_ts_ms'] for v in snapshots.values()),default=None),
                   oldest_flow_ms=max((now-v['active']['exchange_ts_ms'] for v in snapshots.values() if 'active' in v),default=None))
    return snapshots,metrics
