import unittest
from position_state import PositionState

class PendingReviewTest(unittest.TestCase):
    def setUp(self):
        self.p=PositionState(':memory:')
        self.addCleanup(self.p.close)
        self.p.add('a','TEST',8,10,15)
    def update(self,price,ts=1):
        return self.p.update('a','TEST',ts,price,1,2,list(range(1,16)),fresh=True,continuous=True)
    def test_stop_requires_review(self):
        self.update(8)
        self.assertEqual(self.p.pending_review(),[('a','TEST',1,'STOP')])
    def test_target_requires_review(self):
        self.update(15)
        self.assertEqual(self.p.pending_review(),[('a','TEST',1,'TARGET')])
    def test_near_stop_not_terminal(self):
        self.update(11)
        self.assertEqual(self.p.pending_review(),[])
    def test_terminal_not_overwritten(self):
        self.update(8)
        self.update(15,2)
        self.assertEqual(self.p.pending_review(),[('a','TEST',1,'STOP')])
