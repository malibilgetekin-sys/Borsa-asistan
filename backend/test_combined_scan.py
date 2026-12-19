import unittest
from combined_scan import scan

class CombinedTest(unittest.TestCase):
    def setUp(self):
        self.q={'ABC':dict(exchange_ts_ms=100000,source='TEST')}
        self.rows=[dict(source='TEST',execution_id=str(i),exchange_ts_ms=100000-(45000-i*1000 if i<5 else (9-i)*1000),aggressor_side='SELL' if i<5 else 'BUY',quantity=10,price=10+i*.01) for i in range(10)]
    def run_scan(self, universe=('ABC',)):
        return scan(self.q,{}, {'ABC':self.rows},100000,3000,universe)
    def test_reversal(self):
        r=self.run_scan(); self.assertEqual(r['reversals'][0]['direction'],'UP'); self.assertFalse(r['provider_verified']); self.assertEqual(r['qualified'],0)
    def test_universe(self): self.assertEqual(self.run_scan(('XYZ',))['reversals'],[])
    def test_stale(self):
        self.q['ABC']['exchange_ts_ms']=90000; self.assertEqual(self.run_scan()['reversals'],[])
    def test_truncated(self):
        self.rows*=100; self.assertEqual(self.run_scan()['reversals'],[])
    def test_source(self):
        self.q['ABC']['source']='OTHER'; self.assertEqual(self.run_scan()['reversals'],[])
