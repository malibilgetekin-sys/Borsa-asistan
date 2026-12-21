"""Adapter boundary. No assumptions about Matriks endpoints, encoding or authentication."""
import json
import os
import re
import time
from pathlib import Path


def universe(now):
    """Reload an atomically replaced, dated symbol export on each scan."""
    if os.getenv("BIST_SHARE_CATALOG") and os.getenv("BIST_DYNAMIC_CATALOG")=="verified":
        import catalog
        symbols=sorted(k for k,v in catalog.current()["shares"].items() if v["state"]=="ACTIVE")
        if not symbols:raise ValueError("no active shares")
        return symbols,"verified_catalog"
    path=os.getenv('BIST_UNIVERSE_FILE')
    if not path:
        symbols=[s.strip().upper() for s in os.getenv('BIST_SYMBOLS','').split(',') if s.strip()]
        mode='manual'
    else:
        with Path(path).open('rb') as f:
            raw=f.read(262145)
        if len(raw)>262144:
            raise ValueError('universe too large')
        doc=json.loads(raw)
        if not isinstance(doc,dict) or not all(type(doc.get(k)) is int for k in ('as_of_ms','expires_ms','count')):
            raise ValueError('invalid universe metadata')
        symbols=doc.get('symbols')
        if not (doc['as_of_ms']<=now<doc['expires_ms'] and isinstance(symbols,list)
                and 0<len(symbols)==doc['count'] and len(set(symbols))==len(symbols)):
            raise ValueError('expired or incomplete universe')
        mode='dated_export'
        # Opt-in contract for an authorized full instrument export, never a quote list.
        if os.getenv('BIST_DYNAMIC_CATALOG')=='1':
            if doc.get('complete') is not True or not 1<=len(symbols)<=10000:
                raise ValueError('not a complete catalog')
            mode='full_catalog'
    if not all(isinstance(s,str) and re.fullmatch('[A-Z0-9.]{2,20}',s) for s in symbols):
        raise ValueError('invalid symbol')
    expected=int(os.getenv('BIST_EXPECTED_COUNT','0'))
    if mode!="full_catalog" and expected and (len(set(symbols))!=expected or len(symbols)!=expected):
        raise ValueError('universe size mismatch')
    return sorted(set(symbols)),mode


def supervise(adapter, accept, invalidate, stop, batch_size, clock=time.monotonic):
    """Blocking driver for an authorized, read-only adapter with bounded I/O timeouts.

    read() must return (local_sequence, normalized_record) or raise on loss of
    continuity, including upstream sequence loss. No guessed provider protocol.
    """
    if type(batch_size) is not int or batch_size<1:
        raise ValueError('subscription limit required')
    delay=1
    while not stop.is_set():
        try:
            symbols,_=universe(int(time.time()*1000))
            if not symbols:
                raise ValueError('empty subscription')
            if isinstance(adapter,LicensedStream) and len(symbols)>adapter.limit:
                raise ValueError("insufficient universe entitlement")
            adapter.connect()
            for start in range(0,len(symbols),batch_size):
                adapter.subscribe(symbols[start:start+batch_size])
            previous=None
            check=clock()+30
            while not stop.is_set():
                seq,record=adapter.read()
                if type(seq) is not int or seq<0 or (previous is not None and seq!=previous+1):
                    raise ValueError('sequence gap')
                if clock()>=check:
                    if universe(int(time.time()*1000))[0]!=symbols:
                        break
                    check=clock()+30
                    delay=1
                accept(record)
                previous=seq
        except Exception:
            print('Akış kesildi. Abonelik yenilenecek.',flush=True)
        finally:
            invalidate()
            try:
                adapter.close()
            except Exception:
                pass
        stop.wait(delay)
        delay=min(60,delay*2)


def corroborate(primary,secondary,source,now,age):
    if (not source or primary['source']==source or secondary.get('source')!=source
        or primary['symbol']!=secondary.get('symbol')):return False
    for record in (primary,secondary):
        ts=record.get('exchange_ts_ms')
        if type(ts)!=int or not 0<=now-ts<=age:return False
        if record.get('status')!='LIVE':return False
    return (abs(primary['exchange_ts_ms']-secondary['exchange_ts_ms'])<=500
            and all(primary.get(k) is not None and primary[k]==secondary.get(k)
                    for k in ('last','volume','bid','ask')))


def compare_stream(kind,payload,source,now,age):
    """Strict comparisons only when both adapters use the same normalized units."""
    if not source:return True
    fields={'order-book':('bids','asks'),'trade':('price','quantity','execution_id','aggressor_side'),
            'akde':('entries',)}
    if kind not in fields or not isinstance(payload,dict):return False
    ref=payload.get('reference')
    if not isinstance(ref,dict) or ref.get('source')!=source or payload.get('source')==source:return False
    for row in (payload,ref):
        stamp=row.get('exchange_ts_ms')
        if row.get('status')!='LIVE' or type(stamp)!=int or not 0<=now-stamp<=age:return False
    if abs(payload['exchange_ts_ms']-ref['exchange_ts_ms'])>500:return False
    for key in ('symbol',)+fields[kind]:
        if key not in payload or key not in ref:return False
        left,right=payload[key],ref[key]
        if key=='entries':
            if not isinstance(left,list) or not isinstance(right,list):return False
            left,right=sorted(left,key=str),sorted(right,key=str)
        if json.dumps(left,sort_keys=True)!=json.dumps(right,sort_keys=True):return False
    return True


class LicensedStream:
    """Internal interface for a site-installed, read-only decoder. No wire format assumptions."""
    paths=frozenset('/internal/v1/'+p for p in
        ('quote','order-book','depth-parts','trade','akde','feed-status'))

    def __init__(self,decoder,source,limit):
        if not source or type(limit)!=int or limit<1:
            raise ValueError('missing source or subscription limit')
        self.decoder,self.source,self.limit=decoder,source,limit
        self.active=set()

    def connect(self):
        self.active.clear()
        self.decoder.connect()

    def subscribe(self,symbols):
        group=set(symbols)
        if not group or len(group)!=len(symbols) or group & self.active or len(group)+len(self.active)>self.limit:
            raise ValueError('invalid subscription')
        self.decoder.subscribe(tuple(symbols))
        self.active.update(group)

    def read(self):
        sequence,(path,data)=self.decoder.read()
        if path not in self.paths or not isinstance(data,dict) or data.get('source')!=self.source:
            raise ValueError('untrusted stream')
        if path!='/internal/v1/feed-status' and data.get('symbol') not in self.active:
            raise ValueError('unsubscribed symbol')
        return sequence,(path,data)

    def close(self):
        self.active.clear()
        self.decoder.close()
