"""Isolated synthetic ingress benchmark. No network, external storage or credentials."""
import json, os, resource, statistics, sys, time
from pathlib import Path

if __name__!='__main__':
    raise ImportError('Run load_test.py as a standalone script')
cycles=int(sys.argv[1]) if len(sys.argv)>1 else 8
assert 2<=cycles<=500
for key in ('POSITION_DB','SNAPSHOT_DB','BIST_UNIVERSE_FILE','BIST_FEED_SOURCE','FI_TOKEN_FILE','FI_CACHE','FI_EXPORT'):
    os.environ.pop(key,None)
symbols=['FX%04d'%i for i in range(576)]
os.environ.update(BIST_SYMBOLS=','.join(symbols),BIST_EXPECTED_COUNT='576',MAX_MARKET_DATA_AGE_MS='3000')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import server,depth
levels=depth.required()
latencies=[]
sent=0
start=time.perf_counter()
for seq in range(cycles):
    for index,sym in enumerate(symbols):
        base=dict(symbol=sym,source='SYNTHETIC',status='LIVE',exchange_ts_ms=time.time_ns()//1000000)
        bid,ask=(20,70) if index%2 else (70,20)
        def put(kind,**args):
            global sent
            server.accept_record(('/internal/v1/'+kind,dict(base,**args)))
            sent+=1
        put('quote',bid=99.9,ask=100,last=100,volume=1000+seq)
        put('order-book',bids=[dict(price=99.9-i*.1,quantity=bid) for i in range(levels)],
            asks=[dict(price=100+i*.1,quantity=ask) for i in range(levels)])
        put('akde',entries=[['X',bid,ask],['Y',ask,bid]])
        for n in range(5):
            put('trade',price=100,quantity=5,execution_id=f'{seq}-{n}',aggressor_side='BUY' if bid>ask else 'SELL')
    t=time.perf_counter()
    result=server.current_scan()
    latencies.append(1000*(time.perf_counter()-t))
    if seq%25==0:print(seq,round(time.process_time(),2),Path("/proc/self/statm").read_text().split()[1],flush=True,file=sys.stderr)
    assert result['universe_size']==576 and result['provider_verified'] is False
    assert not result['candidates']['up'] and not result['candidates']['down']
    assert all(len(rows)<=1000 for rows in server._trades.values())
    if seq==0:
        assert result['covered']==576 and len(result['buy_pressure'])==len(result['sell_pressure'])==5
elapsed=time.perf_counter()-start
print(json.dumps(dict(depth=levels,mode='simulation, in-process, RAM SQLite',events=sent,cycles=cycles,
    seconds=round(elapsed,2),events_per_second=round(sent/elapsed),
    median_scan_ms=round(statistics.median(latencies),2),max_scan_ms=round(max(latencies),2),
    peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
