import unittest
from position_pipeline import PositionPipeline
from position_state import PositionState

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.state=PositionState(':memory:'); self.addCleanup(self.state.close)
        self.state.add('a','TEST',8,10,15)
        self.q=dict(symbol='TEST',status='LIVE',source='TEST_FEED',exchange_ts_ms=100,last=8)
        self.ctx=dict(as_of_ms=100,continuous=True,atr=1,multiplier=2,levels=list(range(1,16)))
    def run_hook(self):
        return PositionPipeline(self.state,'TEST_FEED',lambda s,t:self.ctx).on_quote(self.q,100,10)
    def test_stop(self):
        self.assertEqual(len(self.run_hook()),1); self.assertEqual(self.state.history('a'),[(100,'STOP')]); self.assertEqual(self.run_hook(),[])
    def test_missing(self):
        self.ctx=None; self.assertEqual(self.run_hook(),[])
    def test_future_context(self):
        self.ctx['as_of_ms']=101; self.assertEqual(self.run_hook(),[])
    def test_stale_context(self):
        self.ctx['as_of_ms']=89; self.assertEqual(self.run_hook(),[])
    def test_wrong_source(self):
        self.q['source']='OTHER'; self.assertEqual(self.run_hook(),[])
    def test_incomplete_context(self):
        del self.ctx['atr']; self.assertEqual(self.run_hook(),[])
    def test_invalid_context_type(self):
        self.ctx='invalid'; self.assertEqual(self.run_hook(),[])
    def test_stale_quote_does_not_request_context(self):
        from unittest.mock import Mock
        context=Mock(side_effect=AssertionError('unexpected lookup'))
        self.assertEqual(PositionPipeline(self.state,'TEST_FEED',context).on_quote(self.q,111,10),[])
        context.assert_not_called()

    def test_delayed_quote(self):
        self.q['status']='DELAYED'; self.assertEqual(self.run_hook(),[])
    def test_missing_status(self):
        del self.q['status']; self.assertEqual(self.run_hook(),[])
