import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from email.message import Message
import feed
import push
import server
import test_gateway_http_e2e as http


class Gateway(unittest.TestCase):
    setUp=http.GatewayHTTPTests.setUp
    tearDown=http.GatewayHTTPTests.tearDown
    request=http.GatewayHTTPTests.request

    def test_pair(self):
        key='Q'*36
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,
                PAIR_TOKEN=key,FCM_ANDROID_KEY='x'*36,FCM_APP_ID='1:123:android:abcd',
                FCM_PROJECT_ID='sample-project',FCM_SENDER_ID='123',FCM_DEVICE_FILE=folder+'/device'):
            config='/v1/pair/config'
            reg='/v1/pair/register'
            for wrong in ('client-test','ingest-test',''):
                self.assertEqual(self.request('POST',config,wrong,{})[0],401)
            status,data=self.request('POST',config,key,{})
            self.assertEqual(status,200)
            self.assertEqual(set(data),{'sender','project','app','key'})
            self.assertEqual(self.request('POST',reg,key,{'project':'other','token':'r'*80})[0],422)
            self.assertEqual(self.request('POST',reg,key,{'project':data['project'],'token':'r'*80})[0],200)
            self.assertEqual((Path(folder)/'device').stat().st_mode & 0o777,0o600)

    def test_disconnect(self):
        quote=http.GatewayHTTPTests.quote(self)
        server.accept_record(('/internal/v1/quote',quote))
        server.invalidate_stream()
        self.assertFalse(server._quotes)
        self.assertIsNone(self.request('GET','/v1/market/THYAO','client-test')[1]['quote'])

    def test_stale_universe(self):
        with patch.dict(os.environ,BIST_UNIVERSE_FILE='/nonexistent/bist-file'):
            self.assertEqual(self.request('GET','/v1/scan/experimental','client-test')[0],503)

    def test_rollover(self):
        server._trades['ABC']=[dict(exchange_ts_ms=1)]*1000
        server.current_scan()
        self.assertNotIn('ABC',server._trades)

    def test_fault_recovery(self):
        with patch.object(server,'record_scan',side_effect=[RuntimeError(),None]):
            self.assertFalse(server.scan_cycle())
            self.assertTrue(server.scan_cycle())
            self.assertEqual(server._scan_health['consecutive_errors'],0)


class Operations(unittest.TestCase):
    def test_universe(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,BIST_UNIVERSE_FILE=folder+'/list'):
            path=Path(folder)/'list'
            doc=dict(symbols=['AA','AB'],count=2,as_of_ms=10,expires_ms=20)
            path.write_text(json.dumps(doc))
            self.assertEqual(feed.universe(10)[0],['AA','AB'])
            self.assertRaises(ValueError,feed.universe,20)
            for changes in [dict(symbols=['AA','AA']),dict(count=3),dict(symbols=['AA','!'])]:
                path.write_text(json.dumps(dict(doc,**changes)))
                self.assertRaises(ValueError,feed.universe,15)

    @patch.dict(os.environ,BIST_SYMBOLS='ABC,XYZ,TEST')
    def test_supervisor(self):
        adapter,stop,accept,invalidate=Mock(),Mock(),Mock(),Mock()
        stop.is_set.side_effect=[False,False,False,False,False,True]
        adapter.read.side_effect=[(1,'a'),(3,'b'),ConnectionError()]
        feed.supervise(adapter,accept,invalidate,stop,2)
        accept.assert_called_once_with('a')
        self.assertEqual(invalidate.call_count,2)
        self.assertEqual(adapter.subscribe.call_count,4)
        self.assertEqual(adapter.close.call_count,2)

    def test_ambiguous_headers(self):
        h=server.Handler.__new__(server.Handler)
        h.headers=Message()
        for _ in range(2):
            h.headers['Authorization']='Bearer test'
            h.headers['Content-Length']='10'
        self.assertFalse(h._authorized('test'))
        self.assertRaises(server.ValidationError,h._body)

    @patch('push.HTTPSConnection')
    def test_fcm(self,conn):
        worker=push.Firebase.__new__(push.Firebase)
        worker.credentials,worker.request,worker.path=Mock(),Mock(),Mock()
        worker.project='sample-project'
        worker.path.read_text.return_value='z'*55
        response=conn.return_value.getresponse.return_value
        response.status=200
        response.read.return_value=b'{"name":"projects/sample-project/messages/test"}'
        worker('alarm')
        method,path,body,_=conn.return_value.request.call_args.args
        self.assertEqual((method,path),('POST','/v1/projects/sample-project/messages:send'))
        self.assertEqual(json.loads(body)['message']['android']['ttl'],'15s')
        for status in [401,404,429,503]:
            response.status=status
            self.assertRaises(RuntimeError,worker,'alarm')

    def test_large_universe(self):
        from combined_scan import scan
        quotes,books,trades={},{},{}
        for index in range(1000):
            symbol='FIX'+str(index)
            bid,ask=(80,20) if index%2 else (20,80)
            base=dict(symbol=symbol,source='TEST',exchange_ts_ms=1000)
            quotes[symbol]=dict(base,last=100,bid=99.9,ask=100)
            books[symbol]=dict(base,bids=[dict(price=99.9-j*.1,quantity=bid) for j in range(25)],
                                asks=[dict(price=100+j*.1,quantity=ask) for j in range(25)])
            trades[symbol]=[dict(base,execution_id=str(i),price=100,quantity=1,
                                 aggressor_side='BUY' if bid>ask else 'SELL') for i in range(5)]
        result=scan(quotes,books,trades,1000,3000,quotes)
        self.assertEqual(result['covered'],1000)
        self.assertEqual(len(result['buy_pressure']),5)
        self.assertEqual(len(result['sell_pressure']),5)
        self.assertFalse(result['provider_verified'])
        self.assertEqual(scan(quotes,books,trades,4001,3000,quotes)['covered'],0)
