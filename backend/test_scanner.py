import unittest
from scanner import rank
class ScanTest(unittest.TestCase):
    def setUp(self):
        self.q={'AA':dict(exchange_ts_ms=1000,source='TEST',bid=10,ask=10.01,last=10)}
        self.b={'AA':dict(exchange_ts_ms=1000,source='TEST',bids=[dict(price=10,quantity=90)],asks=[dict(price=10.01,quantity=10)])}
        self.t={'AA':[dict(exchange_ts_ms=1000,source='TEST',quantity=10,aggressor_side='BUY',execution_id=str(i)) for i in range(5)]}
    def scan(self): return rank(self.q,self.b,self.t,1001,3000,['AA','BB'])
    def test_buy(self): self.assertEqual(self.scan()['buy_pressure'][0]['symbol'],'AA')
    def test_coverage(self): self.assertEqual(self.scan()['universe_size'],2)
    def test_stale(self): self.q['AA']['exchange_ts_ms']=-5000; self.assertEqual(self.scan()['qualified'],0)
    def test_unknown(self): self.t['AA'][0]['aggressor_side']='UNKNOWN'; self.assertEqual(self.scan()['qualified'],0)
    def test_conflict(self): self.b['AA']['asks'][0]['quantity']=1000; self.assertEqual(self.scan()['qualified'],0)
    def test_source(self): self.b['AA']['source']='OTHER'; self.assertEqual(self.scan()['qualified'],0)
    def test_sell(self):
        self.b['AA']['asks'][0]['quantity']=1000
        for t in self.t['AA']: t['aggressor_side']='SELL'
        self.assertEqual(self.scan()['sell_pressure'][0]['symbol'],'AA')
    def test_duplicate(self):
        self.t['AA']=[self.t['AA'][0]]*5
        self.assertEqual(self.scan()['qualified'],0)
    def test_missing_id(self):
        del self.t['AA'][0]['execution_id']
        self.assertEqual(self.scan()['qualified'],0)
    def test_conflicting_duplicate(self):
        self.t['AA'].append(dict(self.t['AA'][0],quantity=999))
        self.assertEqual(self.scan()['qualified'],0)
    def test_repeat_not_counted(self):
        self.t['AA'].append(dict(self.t['AA'][0]))
        self.assertEqual(self.scan()['buy_pressure'][0]['trade_count'],5)
    def test_missing(self): self.t.clear(); self.assertEqual(self.scan()['qualified'],0)
    def test_full_buffer(self):
        self.t["AA"] *= 200
        self.assertEqual(self.scan()["covered"],0)
    def test_top_five(self):
        symbols = ["A"+str(i) for i in range(8)]
        q,b,t = ({s: table["AA"] for s in symbols} for table in (self.q,self.b,self.t))
        result = rank(q,b,t,1001,3000,symbols)
        self.assertEqual(result["covered"],8)
        self.assertEqual([r["symbol"] for r in result["buy_pressure"]],symbols[:5])
if __name__=='__main__': unittest.main()
