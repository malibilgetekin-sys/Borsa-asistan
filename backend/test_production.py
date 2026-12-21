import unittest
from unittest.mock import patch
import sentinel, feed, research, continuity


class Production(unittest.TestCase):
    def test_agreement(self):
        q=dict(source='A',symbol='ABC',exchange_ts_ms=1000,last=1,bid=1,ask=2,volume=20,status='LIVE')
        r=dict(q,source='B')
        self.assertTrue(feed.corroborate(q,r,'B',1100,1000))
        for invalid in [dict(volume=21),dict(symbol='XYZ'),dict(exchange_ts_ms=400),dict(status='DELAYED'),dict(source='A')]:
            self.assertFalse(feed.corroborate(q,dict(r,**invalid),'B',1100,1000))

    def test_deadman(self):
        data=dict(status='ok',service='bist-assistant-gateway',scan_ok=True,scan_ms=123,universe=576)
        self.assertTrue(sentinel.check(data,124))
        self.assertFalse(sentinel.check(data,400000))
        with patch.dict('os.environ',BIST_REMOTE_HEALTH='https://example.invalid/health',BIST_HEARTBEAT='https://example.invalid/beat'),patch.object(sentinel,'request',side_effect=TimeoutError()) as req:
            self.assertEqual(sentinel.main(),1)
            self.assertEqual(req.call_count,1)

    def test_direction(self):
        s=object.__new__(continuity.Store)
        s.memory={'ABC':[dict(state='İZLE',change=-1),dict(state='YENİDEN ALIM İZLE',change=-2),dict(state='BEKLE',change=20)]}
        self.assertIn('1/2',s.performance())
        self.assertIn('işlem riski',research.topics('İhale iptali'))
