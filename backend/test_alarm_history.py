import unittest
import tempfile
from pathlib import Path
from alarm_history import AlarmHistory

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'alarms.db'
        self.h=AlarmHistory(self.path)
    def tearDown(self):
        self.h.close(); self.tmp.cleanup()
    def test_duplicate(self):
        self.assertTrue(self.h.record('a',1,'NEAR_STOP'))
        self.assertFalse(self.h.record('a',2,'NEAR_STOP'))
        self.assertEqual(self.h.history('a'),[(1,'NEAR_STOP')])
    def test_rearm(self):
        self.h.record('a',1,'NEAR_STOP'); self.h.record('a',2,'NONE')
        self.assertTrue(self.h.record('a',3,'NEAR_STOP'))
    def test_terminal(self):
        self.h.record('a',1,'STOP')
        self.assertFalse(self.h.record('a',2,'TARGET'))
    def test_target_terminal(self):
        self.h.record('a',1,'TARGET')
        self.assertFalse(self.h.record('a',2,'STOP'))
    def test_stale(self):
        self.h.record('a',2,'NONE')
        self.assertFalse(self.h.record('a',1,'STOP'))
    def test_unavailable(self):
        self.h.record('a',1,'NEAR_STOP'); self.h.record('a',2,'DATA_UNAVAILABLE')
        self.assertFalse(self.h.record('a',3,'NEAR_STOP'))
    def test_restart(self):
        self.h.record('a',1,'NEAR_STOP'); self.h.close(); self.h=AlarmHistory(self.path)
        self.assertFalse(self.h.record('a',2,'NEAR_STOP'))
        self.assertEqual(self.h.history('a'),[(1,'NEAR_STOP')])
    def test_separate(self):
        self.h.record('a',1,'STOP')
        self.assertTrue(self.h.record('b',1,'STOP'))
    def test_invalid(self):
        with self.assertRaises(ValueError): self.h.record('a',1,'WRONG')
