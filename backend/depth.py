"""Join normalized parts of ONE authenticated snapshot. Never infer a sequence."""
import os

OPTIONS=(10,15,20,25)

def required():
    value=os.getenv("BIST_DEPTH","25")
    if value not in {"10","15","20","25"}:
        raise ValueError("BIST_DEPTH must be 10, 15, 20 or 25")
    return int(value)

def assemble(parts):
    if not isinstance(parts,list) or not 1<=len(parts)<=25:
        raise ValueError('invalid part count')
    keys=('symbol','source','exchange_ts_ms','snapshot_id','session','status')
    if not all(isinstance(x,dict) for x in parts):
        raise ValueError('expected objects')
    head=parts[0]
    if any(not isinstance(head.get(k),str) or not head[k].strip() for k in ('snapshot_id','session')):
        raise ValueError('snapshot identity required')
    for part in parts:
        if any(part.get(k)!=head.get(k) for k in keys) or type(part.get('offset')) is not int:
            raise ValueError('mixed snapshot')
    bids,asks=[],[]
    for part in sorted(parts,key=lambda p:p['offset']):
        if part['offset']!=len(bids) or not all(isinstance(part.get(k),list) for k in ('bids','asks')):
            raise ValueError('missing or overlapping levels')
        if len(part['bids'])!=len(part['asks']) or not part['bids']:
            raise ValueError('incomplete sides')
        bids.extend(part['bids'])
        asks.extend(part['asks'])
    if len(bids)!=required():
        raise ValueError('unexpected snapshot size')
    return dict(symbol=head.get('symbol'),source=head.get('source'),
                exchange_ts_ms=head.get('exchange_ts_ms'),status=head.get('status'),
                bids=bids,asks=asks)
