import unittest,tempfile
from pathlib import Path
from position_state import PositionState

class PositionEventsTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'p.db'; self.p=PositionState(self.path); self.p.add('a','TEST',8,10,15)
    def tearDown(self): self.p.close(); self.tmp.cleanup()
    def update(self,ts,price=11,fresh=True):
        return self.p.update('a','TEST',ts,price,1,2,list(range(1,16)),fresh=fresh,continuous=True)
    def test_transition_once(self):
        self.update(1); self.update(2); self.assertEqual(self.p.history('a'),[(1,'NEAR_STOP')])
    def test_restart(self):
        self.update(1); self.p.close(); self.p=PositionState(self.path); self.update(2); self.assertEqual(self.p.history('a'),[(1,'NEAR_STOP')])
    def test_terminal(self):
        self.update(1); self.update(2,8); self.update(3,15); self.assertEqual(self.p.history('a'),[(1,'NEAR_STOP'),(2,'STOP')])
    def test_stale(self):
        self.update(1,fresh=False); self.assertEqual(self.p.history('a'),[])
    def test_atomic_rollback(self):
        self.p.db.execute("CREATE TRIGGER fail_event BEFORE INSERT ON position_events BEGIN SELECT RAISE(ABORT,'test'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError): self.update(1)
        self.assertEqual(self.p.db.execute("SELECT ts FROM positions WHERE id='a'").fetchone(),(0,))
        self.assertEqual(self.p.history('a'),[])
