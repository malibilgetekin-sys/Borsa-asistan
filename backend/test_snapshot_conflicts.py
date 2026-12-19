import unittest
from storage import SnapshotStore

class SnapshotConflicts(unittest.TestCase):
    def setUp(self):
        self.store=SnapshotStore(':memory:')
        self.addCleanup(self.store.close)
        self.quote={'symbol':'THYAO','exchange_ts_ms':1000,'last':100}
    def test_conflict(self):
        self.assertTrue(self.store.put('quote',self.quote))
        self.assertFalse(self.store.put('quote',dict(self.quote,last=99)))
        self.assertEqual(self.store.get('quote','THYAO',1000,3000),self.quote)
    def test_duplicate(self):
        self.assertTrue(self.store.put('quote',self.quote))
        self.assertTrue(self.store.put('quote',self.quote))
    def test_newer(self):
        self.store.put('quote',self.quote)
        new=dict(self.quote,exchange_ts_ms=1001,last=101)
        self.assertTrue(self.store.put('quote',new))
        self.assertEqual(self.store.get('quote','THYAO',1001,3000),new)

    def test_retry_changed_receive_time(self):
        q=dict(self.quote,received_ts_ms=1001)
        self.assertTrue(self.store.put('quote',q))
        self.assertTrue(self.store.put('quote',dict(q,received_ts_ms=1002)))
        self.assertEqual(self.store.get('quote','THYAO',1002,3000),q)
    def test_retry_changed_price_and_receive_time(self):
        q=dict(self.quote,received_ts_ms=1001)
        self.store.put('quote',q)
        self.assertFalse(self.store.put('quote',dict(q,received_ts_ms=1002,last=99)))
