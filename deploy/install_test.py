"""Black-box local rehearsal. Only temporary data, no provider request."""
import http.client
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

def report_error(kind, error, trace):
    import traceback
    lines=traceback.extract_tb(trace)
    if os.getenv('GITHUB_ACTIONS'):
        print('::error::Installer verification '+kind.__name__+' line '+str(lines[-1].lineno))
    sys.__excepthook__(kind,error,trace)
sys.excepthook=report_error

script=Path(__file__).resolve().parents[1]/'kur.py'
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'instance'
    env=dict(os.environ,BIST_HOME=str(root))
    def cmd(*args,ok=True):
        r=subprocess.run([sys.executable,str(script),*args],env=env,capture_output=True,timeout=60)
        if (r.returncode==0)!=ok:
            if os.getenv("GITHUB_ACTIONS"):
                import re
                paths=re.findall(r'([a-z_]+.py)", line ([0-9]+)',r.stderr.decode(errors='replace'))
                errors=re.findall(r'([A-Za-z]+Error|Exception|SystemExit|FAILED|Permission denied)',r.stderr.decode(errors='replace'))
                print(f"::error::Command {args[0]} rc {r.returncode} frames {paths[-6:]} type {errors[-4:]}")
            raise AssertionError((args,r.returncode,r.stderr[-800:]))
        return r.stdout.decode()
    cmd('install')
    active=root/'current'
    original=active.resolve()
    config=active/'data/settings.json'
    settings=json.loads(config.read_text())
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        settings['PORT']=str(sock.getsockname()[1])
    config.write_text(json.dumps(settings))
    db=sqlite3.connect(active/'data/positions.db')
    db.execute("CREATE TABLE marker(v TEXT)")
    db.execute("INSERT INTO marker VALUES('initial')")
    db.commit()
    db.close()
    cmd('run',ok=False)
    symbols=['FIX'+str(i) for i in range(576)]
    now=int(time.time()*1000)
    (active/'data/universe.json').write_text(json.dumps(dict(symbols=symbols,count=576,as_of_ms=now,expires_ms=now+120000)))
    server=subprocess.Popen([sys.executable,str(script),'run'],env=env)
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise AssertionError('start')
            try:
                h=http.client.HTTPConnection('127.0.0.1',int(settings['PORT']),timeout=3)
                h.request('GET','/v1/opportunities',headers={'Authorization':'Bearer '+settings['CLIENT_API_TOKEN']})
                data=json.load(h.getresponse())
                assert data['universe_size']==576 and data['research']==[]
                h.close()
                break
            except ConnectionError:
                time.sleep(.05)
        else:
            raise AssertionError('timeout')
        first=cmd('backup').strip().split()[-1]
        cmd('install',ok=False)
    finally:
        server.terminate()
        server.wait(timeout=5)
    cmd('install')
    assert active.resolve()!=original
    config.write_text('{}')
    previous=active.resolve()
    cmd('install',ok=False)
    assert active.resolve()==previous
    cmd('restore',first)
    assert json.loads(config.read_text())==settings
    db=sqlite3.connect(active/'data/positions.db')
    assert db.execute('SELECT v FROM marker').fetchone()==('initial',)
    db.close()
    previous=active.resolve()
    (root/'backups'/first/'files/data/settings.json').write_text('{}')
    cmd('restore',first,ok=False)
    assert active.resolve()==previous
    print('PASS isolated install, 576 offline, online SQLite backup, lock, upgrade, rollback, restore, corruption rejection')
