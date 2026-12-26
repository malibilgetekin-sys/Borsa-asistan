import json
import threading
import time
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import server
from storage import SnapshotStore

class GatewayHTTPTests(unittest.TestCase):
    def setUp(self):
        from test_catalog import fixture
        fixture(self)
        self.store = SnapshotStore(':memory:')
        self.patch = patch.multiple(server, CLIENT_TOKEN='client-test', INGEST_TOKEN='ingest-test', _store=self.store, _quotes={}, _books={}, _trades={}, _position_pipeline=None, _counters=dict.fromkeys(server._counters,0))
        self.patch.start()
        self.http = ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, kwargs={'poll_interval':.01}, daemon=True)
        self.thread.start()
    def tearDown(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join(); self.patch.stop()
    def request(self, method, path, token, payload=None):
        conn=HTTPConnection('127.0.0.1',self.http.server_port,timeout=2)
        try:
            conn.request(method,path, None if payload is None else json.dumps(payload), {'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            response=conn.getresponse(); return response.status,json.loads(response.read())
        finally: conn.close()
    def quote(self):
        return dict(symbol='THYAO',status='LIVE',last=100,bid=99.9,ask=100.1,volume=1000,source='TEST',exchange_ts_ms=int(time.time()*1000))
    def test_sync_alert_revision(self):
        import base64,os,tempfile,continuity,cost_cycle,opportunity_alerts
        token='t'*40
        alerts=opportunity_alerts.Alerts()
        alerts.active={'ABC':{}}
        payload=dict(op='store',base='',data=base64.b64encode(b'BST1'+os.urandom(80)).decode(),
                     watch=dict(rows=[],ticks=3))
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,BIST_VAULT_TOKEN=token):
            store=continuity.Store(temp,'z'*44,cost_cycle.Monitor())
            try:
                with patch.multiple(server,_persistent=store,_alerts=alerts):
                    self.assertEqual(self.request('POST','/v1/sync',token,payload)[0],200)
                    self.assertFalse(alerts.active)
                    alerts.active={'XYZ':{}}
                    self.assertEqual(self.request('POST','/v1/sync',token,payload)[0],200)
                    self.assertIn('XYZ',alerts.active)
            finally:store.db.close()

    def test_ingest_read_roundtrip(self):
        self.assertEqual(self.request('POST','/internal/v1/quote','ingest-test',self.quote())[0],202)
        status,body=self.request('GET','/v1/market/THYAO','client-test')
        self.assertEqual(status,200); self.assertEqual(body['quote']['last'],100)
        self.assertEqual(body['quote']['source'],'TEST')
    def test_separate_permissions(self):
        self.assertEqual(self.request('POST','/internal/v1/quote','client-test',self.quote())[0],401)
        self.assertEqual(self.request('GET','/v1/market/THYAO','ingest-test')[0],401)
    def test_stale_rejected(self):
        q=self.quote(); q['exchange_ts_ms']-=server.MAX_AGE_MS+1000
        self.assertEqual(self.request('POST','/internal/v1/quote','ingest-test',q)[0],422)
        self.assertIsNone(self.request('GET','/v1/market/THYAO','client-test')[1]['quote'])
    def test_provider_not_connected(self):
        self.assertFalse(self.request('GET','/v1/status','client-test')[1]['provider_connected'])

class ScanContract(unittest.TestCase):
    setUp = GatewayHTTPTests.setUp
    tearDown = GatewayHTTPTests.tearDown
    request = GatewayHTTPTests.request

    @patch.dict('os.environ', {'BIST_SYMBOLS':'AAA,BBB,AAA'})
    def test_empty_scan(self):
        status, data = self.request('GET','/v1/scan/experimental','client-test')
        self.assertEqual(status,200)
        self.assertEqual((data['covered'], data['universe_size']), (0,2))
        self.assertFalse(data['provider_verified'])
        self.assertEqual(data['buy_pressure'], [])

    def test_bad_source(self):
        for source in (None, '', 'a'*41, '  TEST'):
            with self.assertRaises(server.ValidationError):
                server.validate_quote(dict(GatewayHTTPTests.quote(self), source=source))

    @patch.dict('os.environ', {'BIST_SYMBOLS':'THYAO,ABC'})
    def test_book_and_executions(self):
        quote=GatewayHTTPTests.quote(self)
        common={k:quote[k] for k in ('symbol','source','exchange_ts_ms','status')}
        book=dict(common,
                  bids=[dict(price=99.9-i*.1,quantity=90) for i in range(25)],
                  asks=[dict(price=100.1+i*.1,quantity=10) for i in range(25)])
        def put(kind, data):
            self.assertEqual(self.request('POST','/internal/v1/'+kind,'ingest-test',data)[0],202)
        put('quote',quote)
        put('order-book',book)
        for i in range(5):
            put('trade',dict(common,price=100.1,quantity=5,aggressor_side='BUY',execution_id=str(i)))
        status,result=self.request('GET','/v1/scan/experimental','client-test')
        self.assertEqual(status,200)
        self.assertEqual(result['covered'],1)
        self.assertEqual(result['buy_pressure'][0]['symbol'],'THYAO')
        self.assertEqual(result['sell_pressure'],[])
        self.assertFalse(result['provider_verified'])

    @patch.dict('os.environ', {'BIST_SYMBOLS':'ABC'})
    def test_history(self):
        from collections import deque
        with patch.object(server,'_history',deque(maxlen=60)):
            for _ in range(62):
                server.record_scan()
            path='/v1/scan/history'
            self.assertEqual(self.request('GET',path,'ingest-test')[0],401)
            status,result=self.request('GET',path,'client-test')
            self.assertEqual(status,200)
            self.assertEqual(len(result['samples']),60)
            self.assertEqual(result['samples'][0]['covered'],0)
            self.assertEqual(result['samples'][0]['universe_size'],1)

    def test_research_permissions(self):
        path='/internal/v1/research'
        data=dict(kind='NEWS',symbol='ABC',source='UNIT',available_ms=int(time.time()*1000),event_id='x',title='Test')
        self.assertEqual(self.request('POST',path,'client-test',data)[0],401)
        self.assertEqual(self.request('GET','/v1/research/ABC','ingest-test')[0],401)
        for invalid in [None,dict(data,source=''),dict(data,available_ms=True),dict(data,kind='other')]:
            self.assertEqual(self.request('POST',path,'ingest-test',invalid)[0],422)
        self.assertEqual(self.request('POST',path,'ingest-test',dict(data,verified=True))[0],202)
        status,result=self.request('GET','/v1/research/ABC','client-test')
        self.assertEqual(status,200)
        self.assertEqual(result['status'],'BEKLE')
        self.assertFalse(result['provider_verified'])

    def test_depth_choice(self):
        import os
        for n in (10,15,20,25):
            with self.subTest(n=n),patch.dict(os.environ,BIST_DEPTH=str(n)):
                base=dict(symbol='ABC',source='UNIT',exchange_ts_ms=int(time.time()*1000),session='S',status='LIVE',snapshot_id=str(n))
                def part(i,end):
                    return dict(base,offset=i,bids=[dict(price=99-j,quantity=1) for j in range(i,end)],
                        asks=[dict(price=100+j,quantity=1) for j in range(i,end)])
                for size in (n-1,n+1):
                    self.assertEqual(self.request('POST','/internal/v1/order-book','ingest-test',part(0,size))[0],422)
                self.assertEqual(self.request('POST','/internal/v1/depth-parts','ingest-test',[part(5,n),part(0,5)])[0],202)
                status,data=self.request('GET','/v1/market/ABC','client-test')
                self.assertEqual((status,data['depth_levels'],len(data['order_book']['asks'])),(200,n,n))

    def test_join_depth(self):
        base=dict(symbol='ABC',source='UNIT',exchange_ts_ms=int(time.time()*1000),
                  session='S',status='LIVE',snapshot_id='A')
        def part(i,n):
            return dict(base,offset=i,bids=[dict(price=99-j,quantity=1) for j in range(i,i+n)],
                        asks=[dict(price=100+j,quantity=1) for j in range(i,i+n)])
        first,last=part(0,10),part(10,15)
        for parts in ([first],[first,first],[first,dict(last,session='X')],[first,dict(last,snapshot_id='B')],
                      [first,dict(last,source='OTHER')],[first,part(11,14)]):
            self.assertEqual(self.request('POST','/internal/v1/depth-parts','ingest-test',parts)[0],422)
        self.assertEqual(self.request('POST','/internal/v1/depth-parts','ingest-test',[last,first])[0],202)
        status,data=self.request('GET','/v1/market/ABC','client-test')
        self.assertEqual(status,200)
        self.assertEqual(data['order_book']['bids'][24]['price'],75)

    def test_join_akde_volume_depth(self):
        q=GatewayHTTPTests.quote(self)
        base={k:q[k] for k in ('symbol','source','status','exchange_ts_ms')}
        post=lambda kind,data:self.request('POST','/internal/v1/'+kind,'ingest-test',data)[0]
        read=lambda:self.request('GET','/v1/market/THYAO','client-test')[1]
        self.assertEqual(post('quote',q),202)
        dist=dict(base,entries=[['TEST1',50,15],['TEST2',10,45]])
        self.assertEqual(post('akde',dict(dist,entries=dist['entries']*2)),422)
        self.assertEqual(post('akde',dict(dist,status='DELAYED')),422)
        self.assertEqual(post('akde',dist),202)
        self.assertIsNone(read()['akde'])
        self.assertEqual(post('order-book',dict(base,
            bids=[dict(price=99.9-i*.1,quantity=20) for i in range(25)],
            asks=[dict(price=100.1+i*.1,quantity=15) for i in range(25)])),202)
        result=read()
        self.assertEqual(result['akde']['net'][0],['TEST1',35])
        self.assertEqual(result['quote']['volume'],1000)
        self.assertFalse(result['provider_verified'])
        with patch('server.time.time',return_value=time.time()+5):
            self.assertIsNone(read()['akde'])

    def test_broker_history_http(self):
        import tempfile,continuity,cost_cycle,broker_learning
        with tempfile.TemporaryDirectory() as d:
            vault=continuity.Store(d,'a'*40,cost_cycle.Monitor())
            try:
                engine=broker_learning.Engine(vault)
                with patch.object(server._analysis,'brokers',engine),patch.object(server._analysis,'evidence',return_value=dict(session='SESSION',continuous=True)),patch.object(server._analysis,'verify',return_value=True),patch.object(server,'_akde',{}):
                    q=GatewayHTTPTests.quote(self)
                    post=lambda kind,data:self.request('POST','/internal/v1/'+kind,'ingest-test',data)[0]
                    self.assertEqual(post('quote',q),202)
                    payload=dict(q,entries=[['BOFA',100,20],['B',0,80]],buy_try={'BOFA':9900},window_ms=60000)
                    self.assertEqual(post('akde',dict(payload,buy_try={'B':30})),422)
                    self.assertEqual(post('akde',payload),202)
                    self.assertEqual(post('akde',payload),202)
                    status,result=self.request('GET','/v1/research/THYAO','client-test')
                    self.assertEqual(status,200)
                    leader=result['broker_behavior']['leaders'][0]
                    self.assertEqual((leader['code'],leader['net'],leader['buy_vwap_try']),('BOFA',80,99))
                    self.assertFalse(result['broker_behavior']['usable'])
                    self.assertEqual(result['status'],'BEKLE')
                    self.assertEqual(vault.db.execute('SELECT count(*) FROM broker_memory').fetchone()[0],1)
                    engine.invalidate()
                    self.assertNotIn('broker_behavior',self.request('GET','/v1/research/THYAO','client-test')[1])
            finally:vault.db.close()
