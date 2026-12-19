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
