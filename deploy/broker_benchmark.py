"""Offline, synthetic SQLite throughput. No provider and no phone."""
import json,sys,statistics,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from broker_learning import Engine
from continuity import Store
from cost_cycle import Monitor

def main():
    with tempfile.TemporaryDirectory() as root:
        vault=Store(root,'x'*40,Monitor())
        engine=Engine(vault)
        samples=[]
        try:
            for i in range(2):
                t=100000+i*60000
                for j in range(576):
                    symbol=f'FX{j:04d}'
                    q=dict(symbol=symbol,source='SYNTHETIC',exchange_ts_ms=t,last=100+i)
                    lots={str(k):[k,49-k] for k in range(50)}
                    a=dict(q,window_ms=60000,lots=lots)
                    start=time.monotonic()
                    engine.observe(symbol,symbol,q,a,'day',t,3000)
                    samples.append(1000*(time.monotonic()-start))
                    assert engine.latest[symbol]['forecast']==0
            count=vault.db.execute('SELECT COUNT(*) FROM broker_memory').fetchone()[0]
            assert count==576
            print(json.dumps(dict(mode='synthetic',symbols=count,windows=len(samples),brokers=50,
                median_ms=statistics.median(samples),p95_ms=sorted(samples)[1094],total_seconds=sum(samples)/1000,
                bytes=Path(root,'watch.sqlite').stat().st_size)))
        finally:vault.db.close()

if __name__=='__main__':main()
