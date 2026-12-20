import unittest
from reversal import detect

class ReversalTest(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(source='TEST',execution_id=str(i),exchange_ts_ms=100000- (45000-i*1000 if i<5 else (9-i)*1000),aggressor_side='SELL' if i<5 else 'BUY',quantity=10,price=10+i*.01) for i in range(10)]
    def run_detect(self): return detect(self.rows,100000,'TEST')
    def test_up(self): self.assertEqual(self.run_detect()['direction'],'UP')
    def test_down(self):
        for r in self.rows:
            r['aggressor_side']='BUY' if r['aggressor_side']=='SELL' else 'SELL'; r['price']=20-r['price']
        self.assertEqual(self.run_detect()['direction'],'DOWN')
    def test_duplicate(self):
        self.rows+=self.rows[:]; self.assertEqual(self.run_detect()['trade_count'],10)
    def test_conflict(self):
        self.rows.append(dict(self.rows[0],quantity=11)); self.assertIsNone(self.run_detect())
    def test_unknown(self):
        self.rows[0]['aggressor_side']='UNKNOWN'; self.assertIsNone(self.run_detect())
    def test_no_price_confirmation(self):
        for r in self.rows: r['price']=10
        self.assertIsNone(self.run_detect())
    def test_stale(self): self.assertIsNone(detect(self.rows,110000,'TEST'))
    def test_insufficient(self):
        self.rows.pop(); self.assertIsNone(self.run_detect())
    def test_missing_id(self):
        del self.rows[0]['execution_id']; self.assertIsNone(self.run_detect())
    def test_one_print_dominates(self):
        self.rows[-1]['quantity']=900
        self.assertIsNone(self.run_detect())
    def test_terminal_spike(self):
        for row in self.rows[:-1]:
            row['price']=10
        self.assertIsNone(self.run_detect())
