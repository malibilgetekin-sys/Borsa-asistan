import unittest
from decimal import Decimal
from position_monitor import monitor

class MonitorTest(unittest.TestCase):
    def calc(self, **kw):
        args=dict(price='12',previous_stop='9',high_water='11',atr='0.5',multiplier='2',target='15',valid_levels=[str(Decimal(i)/2) for i in range(16,31)],fresh=True,continuous=True)
        args.update(kw)
        return monitor(**args)
    def test_raise_and_warn(self):
        r=self.calc(); self.assertEqual((r['stop'],r['state']), (Decimal('11'),'NEAR_STOP'))
    def test_gap_stop(self): self.assertEqual(self.calc(price='8')['state'],'STOP')
    def test_target(self): self.assertEqual(self.calc(price='15')['state'],'TARGET')
    def test_stale(self): self.assertEqual(self.calc(fresh=False)['state'],'DATA_UNAVAILABLE')
    def test_auction(self): self.assertEqual(self.calc(continuous=False)['state'],'DATA_UNAVAILABLE')
    def test_no_retroactive_stop(self):
        r=self.calc(price='10',high_water='14'); self.assertEqual(r['stop'],Decimal('9.5')); self.assertNotEqual(r['state'],'STOP')
    def test_invalid_ladder(self):
        with self.assertRaises(ValueError): self.calc(valid_levels=['9','12','11'])
    def test_short_ladder(self): self.assertEqual(self.calc(valid_levels=['9','11','12'])['state'],'DATA_UNAVAILABLE')

    def test_invalid_high_water_below_stop(self):
        with self.assertRaises(ValueError): self.calc(high_water='8')
    def test_invalid_high_water_above_target(self):
        with self.assertRaises(ValueError): self.calc(high_water='16')
    def test_stop_missing_from_ladder(self):
        with self.assertRaises(ValueError): self.calc(valid_levels=['10','11','12','13'])

    def test_irregular_ticks(self):
        result=self.calc(previous_stop=9,high_water=11,atr=5,valid_levels=[8,9,10,11.5,12])
        self.assertEqual(result['ticks_to_stop'],3)
        self.assertEqual(result['state'],'NEAR_STOP')
