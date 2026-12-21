"""Wall-clock test of local encrypted dispatch. No live data and no Firebase."""
import json,resource,secrets,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import continuity,cost_cycle

def run(seconds=86400):
    with tempfile.TemporaryDirectory() as d:
        start=time.monotonic()
        key=secrets.token_hex(32)
        def reopen():
            return continuity.Store(d,key,cost_cycle.Monitor())
        s=reopen()
        i=0
        while True:
            tick=time.monotonic()
            now=int(time.time()*1000)
            alarm=str(i)
            s.enqueue(alarm,'SYNTHETIC',now+60000,now)
            s.save()
            if i%360==0:
                s.db.close()
                s=reopen()
            assert s.take(now)[0]==alarm
            s.ack(alarm,True,now+1)
            assert not s.take(now+2)
            elapsed=time.monotonic()-start
            if i%6==0 or elapsed>=seconds:
                assert s.db.execute('pragma quick_check').fetchone()[0]=='ok'
                print(json.dumps(dict(events=i+1,elapsed=elapsed,cpu=time.process_time(),peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      bytes=Path(d,'watch.sqlite').stat().st_size,local_ms=1000*(time.monotonic()-tick),complete=elapsed>=seconds)),flush=True)
            if elapsed>=seconds:break
            i+=1
            time.sleep(max(0,10-(time.monotonic()-tick)))
        s.db.close()

if __name__=='__main__':run()
