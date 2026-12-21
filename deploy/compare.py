"""Same 576-symbol, 40-second, 40-batch benchmark on sequential extracted builds."""
from pathlib import Path
import json,sys,subprocess,tempfile,zipfile
root=Path(__file__).resolve().parents[1]
for name in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        with zipfile.ZipFile(name) as archive:
            for path in archive.namelist():
                if path.startswith('backend/') and path.endswith('.py') and len(Path(path).parts)==2:
                    archive.extract(path,d)
        code=(root/'deploy/load_test.py').read_text()
        code=code.replace('Path(__file__).resolve().parents[1]','Path('+repr(temp)+')')
        code=code.replace('for seq in range(cycles):','''ingress=[]
for seq in range(cycles):
    time.sleep(max(0,start+seq-time.perf_counter()))
    tick=time.perf_counter()''').replace('    t=time.perf_counter()', '    t=time.perf_counter(); ingress.append(1000*(t-tick))')
        code=code.replace('elapsed=time.perf_counter()-start','''time.sleep(max(0,start+cycles-time.perf_counter()))
elapsed=time.perf_counter()-start
def timing(data):
    ordered=sorted(data)
    return dict(avg=statistics.mean(data),p95=ordered[37],p99=ordered[39],worst=max(data))''')
        code=code.replace('dict(mode=', 'dict(scan_ms=timing(latencies),ingress_ms=timing(ingress),cpu_s=time.process_time(),mode=')
        measured=json.loads(subprocess.check_output([sys.executable,'-B','-c',code,'40']))
        print(json.dumps(dict(version=Path(name).parent.name,**measured)),flush=True)
