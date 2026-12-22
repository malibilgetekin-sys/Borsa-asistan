"""Pure local normalization cost. No API, OAuth, or network requests."""
import json,statistics,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from forinvest import paired,stamp

def main():
    date='2025-01-02T12:00:00+03:00'
    now=stamp(date)
    fields=dict(symbol='s',timestamp='t',buy='b',sell='a',minutes=1,unit='LOT')
    for n in [2,10,50,100,576]:
        quotes=[dict(Code=f'FX{i:04}',DateTime=date,Last=100,TotalVolume=500) for i in range(n)]
        flows=[dict(s=q['Code'],t=date,b=30,a=50) for q in reversed(quotes)]
        times=[]
        for _ in range(100):
            start=time.perf_counter_ns()
            result=paired(quotes,flows,fields,now)
            times.append((time.perf_counter_ns()-start)/1e6)
            assert len(result)==n and all(v['active']['buy']==30 for v in result.values())
        print(json.dumps(dict(mode='synthetic_local_only',symbols=n,cycles=100,
                              median_ms=round(statistics.median(times),4),p95_ms=round(sorted(times)[94],4))))

if __name__=='__main__':main()
