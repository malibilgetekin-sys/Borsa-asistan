"""Adapter boundary. No assumptions about Matriks endpoints, encoding or authentication."""
import json
import os
import re
import time
from pathlib import Path


def universe(now):
    """Reload an atomically replaced, dated symbol export on each scan."""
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
    if not all(isinstance(s,str) and re.fullmatch('[A-Z0-9.]{2,20}',s) for s in symbols):
        raise ValueError('invalid symbol')
    expected=int(os.getenv('BIST_EXPECTED_COUNT','0'))
    if expected and (len(set(symbols))!=expected or len(symbols)!=expected):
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
            adapter.connect()
            for start in range(0,len(symbols),batch_size):
                adapter.subscribe(symbols[start:start+batch_size])
            previous=None
            check=clock()+30
            while not stop.is_set():
                seq,record=adapter.read()
                if type(seq) is not int or (previous is not None and seq!=previous+1):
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
