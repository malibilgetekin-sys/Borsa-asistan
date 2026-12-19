import tempfile
import unittest
from pathlib import Path
from storage import SnapshotStore

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name)/'snapshots.db')
        self.store = SnapshotStore(self.path)
        self.value = {'symbol':'THYAO','exchange_ts_ms':10000,'last':300}
    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
    def test_restart(self):
        self.store.put('quote',self.value)
        self.store.close()
        self.store = SnapshotStore(self.path)
        self.assertEqual(self.store.get('quote','THYAO',11000,3000),self.value)
    def test_stale(self):
        self.store.put('quote',self.value)
        self.assertIsNone(self.store.get('quote','THYAO',13001,3000))
    def test_boundary(self):
        self.store.put('quote',self.value)
        self.assertEqual(self.store.get('quote','THYAO',13000,3000),self.value)
    def test_future(self):
        self.store.put('quote',self.value)
        self.assertIsNone(self.store.get('quote','THYAO',8999,3000))
    def test_out_of_order(self):
        self.store.put('quote',self.value)
        self.assertFalse(self.store.put('quote',dict(self.value,exchange_ts_ms=9999,last=1)))
        self.assertEqual(self.store.get('quote','THYAO',11000,3000)['last'],300)
    def test_newer(self):
        self.store.put('quote',self.value)
        self.assertTrue(self.store.put('quote',dict(self.value,exchange_ts_ms=10001,last=301)))
        self.assertEqual(self.store.get('quote','THYAO',11000,3000)['last'],301)
    def test_isolation(self):
        self.store.put('quote',self.value)
        self.assertIsNone(self.store.get('book','THYAO',11000,3000))
        self.assertIsNone(self.store.get('quote','ASELS',11000,3000))
