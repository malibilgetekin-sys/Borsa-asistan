"""Independent, read-only one-shot probe. No credentials in output or argv."""
import http.client
import json
import os
import shutil
import subprocess
import time


def assess(data,now):
    scanner=data.get('scanner',{})
    last=scanner.get('last_success_ms') or 0
    return dict(gateway=0<=now-data.get('observed_ms',0)<=15000,
                scanner=bool(data.get('universe_valid') and not scanner.get('consecutive_errors') and 0<=now-last<300000),
                connection=data.get('connection')=='CONNECTED',
                live_feed=bool(data.get('provider_verified') and data.get('session')=='OPEN'
                               and data.get('fresh_quotes') and data.get('fresh_books') and data.get('fresh_akde')),
                paired=data.get('device_registered') is True,
                session=data.get('session','UNKNOWN'),oauth='UNKNOWN',delivery='UNKNOWN')


def run():
    report=assess({},int(time.time()*1000))
    for name in ('bist-gateway','bist-api','bist-engine','bist-notify'):
        try:
            report[name]=subprocess.run(['systemctl','is-active','--quiet',name],timeout=4,capture_output=True).returncode==0
        except (OSError,subprocess.TimeoutExpired):
            report[name]=False
    report['disk']=shutil.disk_usage('.').free>256*1024**2
    conn=http.client.HTTPConnection('127.0.0.1',int(os.getenv('PORT','8080')),timeout=4)
    try:
        conn.request('GET','/v1/status',headers={'Authorization':'Bearer '+os.environ['CLIENT_API_TOKEN']})
        res=conn.getresponse()
        if res.status==200:report.update(assess(json.loads(res.read(262144)),int(time.time()*1000)))
    except (OSError,ValueError,KeyError,http.client.HTTPException,TypeError,AttributeError):
        report['gateway']=False
    finally:
        conn.close()
    return report


if __name__=='__main__':
    state=run()
    print(json.dumps(state))
    raise SystemExit(0 if all(state[k] for k in ('gateway','scanner','disk')+tuple(x for x in state if x.startswith('bist-'))) else 1)
