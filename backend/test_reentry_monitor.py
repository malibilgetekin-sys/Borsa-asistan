import unittest
from reentry_monitor import monitor

class ReentryMonitorTest(unittest.TestCase):
    def setUp(self):
        self.q=dict(symbol='TEST',source='TEST',exchange_ts_ms=100000,bid=10,ask=10.1)
        self.rows=[dict(symbol='TEST',source='TEST',execution_id=str(i),exchange_ts_ms=100000-(45000-i*1000 if i<5 else (9-i)*1000),aggressor_side='SELL' if i<5 else 'BUY',quantity=10,price=10+i*.01) for i in range(10)]
    def check(self, exit_ts=50000, continuous=True, target=12):
        return monitor('TEST',self.q,self.rows,100000,3000,11,target,9.8,100,.0009,.0009,exit_ts=exit_ts,continuous=continuous)['eligible']
    def test_confirmed(self): self.assertTrue(self.check())
    def test_before_exit(self): self.assertFalse(self.check(exit_ts=80000))
    def test_stale(self):
        self.q['exchange_ts_ms']=90000; self.assertFalse(self.check())
    def test_closed(self): self.assertFalse(self.check(continuous=False))
    def test_other_symbol(self):
        self.rows[0]['symbol']='OTHER'; self.assertFalse(self.check())
    def test_bad_economics(self): self.assertFalse(self.check(target=10.2))
    def test_no_recovery(self):
        for r in self.rows: r['aggressor_side']='SELL'
        self.assertFalse(self.check())
    def test_crossed(self):
        self.q['bid']=11; self.assertFalse(self.check())
