import time
import unittest
from unittest.mock import patch, Mock
import server
from storage import SnapshotStore
from position_state import PositionState
from position_pipeline import PositionPipeline

class GatewayPipelineTests(unittest.TestCase):
    def setUp(self):
        self.store=SnapshotStore(':memory:'); self.addCleanup(self.store.close)
        self.state=PositionState(':memory:'); self.addCleanup(self.state.close)
        self.state.add('a','TEST',8,10,15)
        now=int(time.time()*1000)
        self.q=dict(symbol='TEST',source='TEST_FEED',status='LIVE',exchange_ts_ms=now,received_ts_ms=now,last=8,bid=8,ask=8,volume=100)
        self.pipeline=PositionPipeline(self.state,'TEST_FEED',lambda s,t:dict(as_of_ms=t,continuous=True,atr=1,multiplier=2,levels=list(range(1,16))))
        for k,v in dict(_store=self.store,_quotes={},_counters={'quotes_received':0},_position_pipeline=self.pipeline).items():
            p=patch.object(server,k,v); p.start(); self.addCleanup(p.stop)
    def test_ingest_stop(self):
        server.accept_quote(self.q); server.accept_quote(self.q)
        self.assertEqual(self.state.history('a'),[(self.q['exchange_ts_ms'],'STOP')])
    def test_disabled(self):
        with patch.object(server,'_position_pipeline',None): server.accept_quote(self.q)
        self.assertEqual(self.state.history('a'),[])
    def test_conflict_not_dispatched(self):
        with patch.object(server,'_position_pipeline',Mock()) as hook:
            server.accept_quote(self.q)
            with self.assertRaises(server.ValidationError): server.accept_quote(dict(self.q,last=9))
            self.assertEqual(hook.on_quote.call_count,1)
    def test_retry_after_failure(self):
        with patch.object(server,'_position_pipeline',Mock()) as hook:
            hook.on_quote.side_effect=RuntimeError('test')
            with self.assertRaises(RuntimeError): server.accept_quote(self.q)
        server.accept_quote(self.q)
        self.assertEqual(len(self.state.history('a')),1)
