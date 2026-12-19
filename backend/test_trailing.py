import unittest
from decimal import Decimal
from trailing import trailing_stop

class TrailingTest(unittest.TestCase):
    def calc(self, **kw):
        args=dict(previous_stop='9',high_water='12',atr='0.6',multiplier='2',target='15',valid_levels=['9','10','10.5','11','12','14','15'],fresh=True,continuous=True)
        args.update(kw)
        return trailing_stop(**args)
    def test_raise_round_down(self): self.assertEqual(self.calc(), Decimal('10.5'))
    def test_no_lower(self): self.assertEqual(self.calc(atr='4'), Decimal('9'))
    def test_stale(self): self.assertIsNone(self.calc(fresh=False))
    def test_auction(self): self.assertIsNone(self.calc(continuous=False))
    def test_target_cap(self): self.assertEqual(self.calc(high_water='20'), Decimal('14'))
    def test_bad_atr(self):
        with self.assertRaises(ValueError): self.calc(atr='NaN')
    def test_bad_ladder(self):
        with self.assertRaises(ValueError): self.calc(valid_levels=['9','11','10'])
    def test_old_off_ladder(self):
        with self.assertRaises(ValueError): self.calc(previous_stop='9.1')
