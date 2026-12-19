import unittest
from alarms import evaluate
class AlarmTests(unittest.TestCase):
    def check(self,p=10,s=9,t=12,old=9,ladder=(9.99,9.98,9.97),fresh=True,continuous=True):
        return evaluate(p,s,t,ladder,old,fresh=fresh,continuous=continuous)
    def test_normal(self): self.assertEqual(self.check(),'NONE')
    def test_three_ticks(self): self.assertEqual(self.check(s=9.97),'NEAR_STOP')
    def test_four_ticks(self): self.assertEqual(self.check(s=9.96),'NONE')
    def test_stop(self): self.assertEqual(self.check(s=10),'STOP')
    def test_gap(self): self.assertEqual(self.check(p=8),'STOP')
    def test_target(self): self.assertEqual(self.check(p=12),'TARGET')
    def test_no_lowering(self): self.assertEqual(self.check(old=10),'STOP')
    def test_stale(self): self.assertEqual(self.check(fresh=False),'DATA_UNAVAILABLE')
    def test_auction(self): self.assertEqual(self.check(continuous=False),'DATA_UNAVAILABLE')
    def test_invalid_ladder(self):
        with self.assertRaises(ValueError): self.check(ladder=(9.99,9.99,9.97))
    def test_invalid_target(self):
        with self.assertRaises(ValueError): self.check(t=9)
    def test_nonfinite(self):
        with self.assertRaises(ValueError): self.check(s=float('nan'))
