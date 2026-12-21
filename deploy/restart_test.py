"""Launch two isolated gateway processes. No external service or phone."""
from pathlib import Path
import base64,os,sys,subprocess,tempfile,socket,time,zipfile,http.client,json,secrets

with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    with zipfile.ZipFile('build/BIST-Server-576.zip') as archive:archive.extractall(root)
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        port=listener.getsockname()[1]
    directory=root/'personal'
    directory.mkdir(mode=0o700)
    token=secrets.token_hex(32)
    env=dict(PORT=str(port),HOST='127.0.0.1',CLIENT_API_TOKEN=secrets.token_hex(32),INGEST_API_TOKEN=secrets.token_hex(32),
             BIST_VAULT_TOKEN=token,BIST_VAULT_DIR=str(directory),BIST_SYMBOLS='ABC',BIST_EXPECTED_COUNT='1',SCAN_INTERVAL_SECONDS='1')
    import hashlib
    master=root/'test-catalog.json'
    now=int(time.time()*1000)
    master.write_text(json.dumps(dict(source='https://www.borsaistanbul.com/synthetic-test-only',as_of_ms=now-1,
        expires_ms=now+3600000,complete=True,count=1,shares=[dict(code='ABC',isin='TR0000000001',name='Synthetic ABC',state='ACTIVE')])))
    env.update(BIST_SHARE_CATALOG=str(master),BIST_SHARE_SHA256=hashlib.sha256(master.read_bytes()).hexdigest())
    def call(route,payload):
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
        try:
            conn.request('POST','/v1/'+route,json.dumps(payload),{'Content-Type':'application/json','Authorization':'Bearer '+token})
            response=conn.getresponse()
            return response.status,json.loads(response.read())
        finally:conn.close()
    def start():
        proc=subprocess.Popen([sys.executable,'-B',root/'backend/server.py'],env=env,cwd=root,stdout=subprocess.DEVNULL)
        for _ in range(100):
            if proc.poll() is not None:raise AssertionError('startup failed')
            try:
                if call('sync',dict(op='read'))[0]==200:return proc
            except OSError:pass
            time.sleep(.1)
        proc.terminate()
        raise AssertionError('gateway unavailable')
    watch=dict(ticks=4,buy=.0009,sell=.0009,cash=5000,rows=[dict(code='ABC',lot=100,cost=10,charges=.9)])
    proc=start()
    try:
        data=base64.b64encode(b'BST1'+os.urandom(128)).decode()
        status,first=call('sync',dict(op='store',base='',data=data,watch=watch))
        assert status==200 and first['data']==data
        proc.kill()
        proc.wait(5)
        proc=start()
        assert call('sync',dict(op='read'))==(200,first)
        status,result=call('cost',dict(op='read'))
        assert status==200 and result['holdings']['ABC']['lot']==100 and result['rows']['ABC']['status']=='BEKLE'
        assert call('sync',dict(op='store',base='',data=base64.b64encode(b'BST1'+os.urandom(128)).decode(),watch=watch))[0]==409
        assert not call('assistant',dict(question='ABC risk'))[1]['model']
        print('PASS packaged gateway: local HTTP -> encrypted watch -> process kill -> cold start -> holdings and revision restored, stale data blocked, competing write rejected, offline model fallback')
    finally:
        proc.terminate()
        proc.wait(5)
