import unittest,tempfile
from pathlib import Path
from position_state import PositionState
class TestPositionState(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'p.db'; self.p=PositionState(self.path); self.p.add('a','TEST',8,10,15)
    def tearDown(self): self.p.close(); self.tmp.cleanup()
    def update(self,ts=1,price=11,symbol='TEST',fresh=True):
        return self.p.update('a',symbol,ts,price,1,2,list(range(1,16)),fresh=fresh,continuous=True)
    def test_restart(self):
        self.update(); self.p.close(); self.p=PositionState(self.path); self.assertIsNone(self.update())
    def test_wrong_symbol(self):
        with self.assertRaises(ValueError): self.update(symbol='OTHER')
    def test_stale(self):
        self.assertIsNone(self.update(fresh=False)); self.assertIsNotNone(self.update())
    def test_terminal(self):
        self.assertEqual(self.update(price=8)['state'],'STOP'); self.assertIsNone(self.update(ts=2))
    def test_duplicate(self):
        self.update(); self.assertIsNone(self.update())
