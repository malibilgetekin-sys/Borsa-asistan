import unittest
from position_state import PositionState
from position_dispatch import dispatch

class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.p = PositionState(':memory:')
        self.addCleanup(self.p.close)
        for ident,symbol in [('a','TEST'),('b','TEST'),('c','OTHER')]:
            self.p.add(ident,symbol,8,10,15)
    def run_quote(self, **kw):
        q = dict(symbol='TEST',last=11,exchange_ts_ms=100,source='TEST_FEED')
        args = dict(now=100,max_age=10,source='TEST_FEED',atr=1,multiplier=2,levels=list(range(1,16)),continuous=True)
        q.update(kw.pop('quote',{})); args.update(kw)
        return dispatch(self.p,q,**args)
    def test_matching_positions(self):
        self.assertEqual([x[0] for x in self.run_quote()],['a','b'])
        self.assertEqual(self.p.history('c'),[])
    def test_duplicate(self):
        self.run_quote(); self.assertEqual(self.run_quote(),[])
    def test_stale(self): self.assertEqual(self.run_quote(now=111),[])
    def test_future(self): self.assertEqual(self.run_quote(now=99),[])
    def test_wrong_source(self): self.assertEqual(self.run_quote(source='OTHER'),[])
    def test_closed(self): self.assertEqual(self.run_quote(continuous=False),[])
    def test_terminal(self):
        self.run_quote(quote={'last':8}); self.assertEqual(self.run_quote(now=101,quote={'exchange_ts_ms':101}),[])
    def test_batch_rolls_back_on_second_position_failure(self):
        from unittest.mock import patch
        original = self.p._update
        def fail_second(ident, *args, **kwargs):
            if ident == 'b': raise RuntimeError('simulated failure')
            return original(ident, *args, **kwargs)
        with patch.object(self.p, '_update', side_effect=fail_second):
            with self.assertRaises(RuntimeError): self.run_quote(quote={'last':8})
        self.assertEqual(self.p.history('a'), [])
        self.assertEqual(self.p.pending_review(), [])
        self.assertEqual([x[0] for x in self.run_quote(quote={'last':8})], ['a','b'])
