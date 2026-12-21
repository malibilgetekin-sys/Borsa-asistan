"""Local service probe or independent remote dead-man probe. No trading data sent."""
import http.client
import json
import os
import subprocess
import time
from urllib.parse import urlsplit


def request(url,body=None):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.fragment:raise ValueError()
    conn=http.client.HTTPSConnection(u.hostname,u.port or 443,timeout=6)
    try:
        conn.request('GET' if body is None else 'POST',(u.path or '/')+('?'+u.query if u.query else ''),body,
                     {'Content-Type':'application/json'})
        res=conn.getresponse()
        if not 200<=res.status<300:raise ValueError()
        return res.read(8192)
    finally:
        conn.close()


def check(data,now):
    return (data.get('service')=='bist-assistant-gateway' and data.get('status')=='ok'
            and data.get('scan_ok') is True and type(data.get('scan_ms')) is int
            and 0<=now-data['scan_ms']<300000 and data.get('universe',0)>0)


def main():
    ok=False
    try:
        if os.getenv('BIST_REMOTE_HEALTH'):
            raw=request(os.environ['BIST_REMOTE_HEALTH'])
        else:
            c=http.client.HTTPConnection('127.0.0.1',int(os.environ['PORT']),timeout=4)
            c.request('GET','/health')
            res=c.getresponse()
            if res.status!=200:raise ValueError()
            raw=res.read(8192)
            c.close()
            subprocess.run(['systemctl','is-active','--quiet','bist-gateway'],check=True,timeout=4)
            for unit in ('bist-engine','bist-api','bist-notify'):
                subprocess.run(['systemctl','is-active','--quiet',unit],check=True,timeout=4)
        ok=check(json.loads(raw),int(time.time()*1000))
    except Exception:
        ok=False
    print('BIST tarama denetimi', 'geçti' if ok else 'başarısız')
    if ok and os.getenv('BIST_HEARTBEAT'):
        try:request(os.environ['BIST_HEARTBEAT'],b'{"ok":true}')
        except Exception:return 2
    return 0 if ok else 1


if __name__=='__main__':raise SystemExit(main())
