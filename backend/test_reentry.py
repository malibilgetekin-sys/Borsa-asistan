import unittest
from reentry import evaluate
class ReentryTests(unittest.TestCase):
    def calc(self, **kw):
        args=dict(exit_price=11,entry_ask=10,target_bid=12,stop_bid=9.5,quantity=100,buy_fee=.0009,sell_fee=.0009,confirmed_recovery=True)
        args.update(kw)
        return evaluate(**args)
    def test_valid(self): self.assertTrue(self.calc()['eligible'])
    def test_unconfirmed(self): self.assertFalse(self.calc(confirmed_recovery=False)['eligible'])
    def test_commission(self): self.assertFalse(self.calc(exit_price=10.01)['eligible'])
    def test_risk(self): self.assertFalse(self.calc(stop_bid=8)['eligible'])
    def test_nan(self): self.assertFalse(self.calc(entry_ask='NaN')['eligible'])
    def test_invalid_stop(self): self.assertFalse(self.calc(stop_bid=10)['eligible'])
    def test_fractional_lot(self): self.assertFalse(self.calc(quantity=1.5)['eligible'])
    def test_net_cost(self): self.assertEqual(self.calc()['cash_saved'],'98.1100')
    def test_slippage(self):
        self.assertFalse(self.calc(slippage=.05)['eligible'])
        self.assertFalse(self.calc(slippage=-.01)['eligible'])
