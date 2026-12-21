"""Validate actual elapsed time and continuous samples from deploy/soak.py."""
import hashlib,json,math,sys,time
from pathlib import Path

def report(raw):
    rows=[json.loads(line) for line in raw.splitlines()]
    prev=None
    for i,r in enumerate(rows):
        if any(type(r[k]) not in (int,float) or not math.isfinite(r[k]) or r[k]<0
               for k in ('elapsed','cpu','events','peak_kib','bytes','local_ms')):
            raise ValueError('invalid measurement')
        if type(r['complete']) is not bool or r['complete']!=(r['elapsed']>=86400):
            raise ValueError('invalid completion flag')
        if prev is None:
            if r['events']!=1 or r['elapsed']>=10:raise ValueError('missing start')
        else:
            n=r['events']-prev['events']
            if (prev['complete'] or type(n)!=int or not 1<=n<=6 or (n!=6 and not r['complete'])
                or not 10*n-1<=r['elapsed']-prev['elapsed']<=10*n+15 or r['cpu']<prev['cpu']):
                raise ValueError('discontinuous samples')
        prev=r
    if not prev:raise ValueError('empty log')
    samples=sorted(r['local_ms'] for r in rows)
    return dict(complete=prev['complete'] and prev['events']>=8550,
        sha256=hashlib.sha256(raw).hexdigest(),events=prev['events'],seconds=prev['elapsed'],
        cpu_seconds=prev['cpu'],peak_kib=max(r['peak_kib'] for r in rows),
        max_db_bytes=max(r['bytes'] for r in rows),sample_count=len(rows),
        sampled_local_ms={k:samples[math.ceil(q*len(rows))-1] for k,q in [('p95',.95),('p99',.99),('max',1)]}
            |dict(mean=sum(samples)/len(rows)))

if __name__=='__main__':
    path=Path(sys.argv[1])
    while True:
        raw=path.read_bytes()
        try:
            data=report(raw)
            if time.time()-path.stat().st_mtime>150 and not data['complete']:
                raise ValueError('stalled')
        except ValueError as e:
            data=dict(complete=False,error=str(e))
        dest=path.with_suffix('.report.json')
        tmp=dest.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,indent=2)+'\n')
        tmp.replace(dest)
        if data['complete']:break
        if 'error' in data or '--watch' not in sys.argv:sys.exit(2)
        time.sleep(30)
