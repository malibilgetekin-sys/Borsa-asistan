import time
import unittest
from unittest.mock import patch
import server
import test_gateway_http_e2e as web
from availability import Availability


class State(unittest.TestCase):
    setUp=web.GatewayHTTPTests.setUp
    tearDown=web.GatewayHTTPTests.tearDown
    request=web.GatewayHTTPTests.request

    @patch.dict('os.environ',BIST_FEED_SOURCE='FEED',BIST_SYMBOLS='THYAO')
    def test_market(self):
        with patch.object(server,'_availability',Availability()):
            status=lambda:self.request('GET','/v1/status','client-test')[1]
            post=lambda row:self.request('POST','/internal/v1/feed-status','ingest-test',row)[0]
            now=time.time_ns()//1000000
            msg=dict(source='FEED',observed_ms=now-5,session='CLOSED',connected=True)
            self.assertEqual(status()['session'],'UNKNOWN')
            self.assertEqual(self.request('POST','/internal/v1/feed-status','client-test',msg)[0],401)
            self.assertEqual(post(msg),202)
            self.assertEqual(status()['session'],'CLOSED')
            self.assertTrue(status()['provider_connected'])
            self.assertEqual(post(msg),422)
            q=dict(web.GatewayHTTPTests.quote(self),source='FEED')
            send=lambda:self.request('POST','/internal/v1/quote','ingest-test',q)[0]
            self.assertEqual(send(),422)
            self.assertEqual(post(dict(msg,session='OPEN',observed_ms=now-4)),202)
            self.assertEqual(send(),202)
            self.assertEqual(status()['fresh_quotes'],1)
            self.assertFalse(status()['provider_verified'])
            self.assertEqual(post(dict(msg,connected=False,observed_ms=now)),202)
            self.assertEqual(status()['connection'],'DISCONNECTED')
            self.assertEqual(status()['session'],'UNKNOWN')
            self.assertEqual(status()['fresh_quotes'],0)

    @patch.dict('os.environ',BIST_FEED_SOURCE='FEED')
    def test_expiry(self):
        a=Availability()
        row=dict(source='FEED',observed_ms=100000,session='OPEN',connected=True)
        for field,value in [('source','OTHER'),('observed_ms',1),('connected',1),('session','FAKE')]:
            with self.assertRaises(ValueError):
                a.receive(dict(row,**{field:value}),100000)
        a.receive(row,100000)
        self.assertEqual(a.state(130001)['connection'],'TIMEOUT')
        self.assertEqual(a.state(130001)['session'],'UNKNOWN')
