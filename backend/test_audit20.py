import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import availability
import watchdog
import continuity
import cost_cycle


class Audit(unittest.TestCase):
    def test_window_halt_and_tamper(self):
        now=1735714800000
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'calendar'
            p.write_text(json.dumps(dict(source='https://www.borsaistanbul.com/test',issued_ms=now-1,
                expires_ms=now+86400000,days={'2025-01-01':dict(windows=[[550,600,'OPENING'],[600,720,'OPEN'],
                [720,730,'CLOSING']],halts=[['ABC',600,620]])})))
            with patch.dict(os.environ,BIST_CALENDAR=str(p),BIST_CALENDAR_SHA256=hashlib.sha256(p.read_bytes()).hexdigest()):
                self.assertEqual(availability.phase(now),'OPEN')
                self.assertEqual(availability.phase(now,'ABC'),'HALTED')
                self.assertEqual(availability.phase(now+7200000),'CLOSING')
                self.assertEqual(availability.phase(now+8000000),'CLOSED')
                p.write_text('{}')
                self.assertEqual(availability.phase(now),'UNKNOWN')

    def test_independent_health(self):
        now=1000000
        data=dict(observed_ms=now,universe_valid=True,scanner=dict(last_success_ms=now),session='CLOSED',connection='CONNECTED')
        result=watchdog.assess(data,now)
        self.assertTrue(result['scanner'] and result['connection'])
        self.assertFalse(result['live_feed'])
        self.assertFalse(watchdog.assess(data,now+400000)['scanner'])

    def test_encrypted_outcomes(self):
        with tempfile.TemporaryDirectory() as root:
            m=cost_cycle.Monitor()
            s=continuity.Store(root,'a'*40,m)
            for t,p in [(1,100),(300001,102)]:
                m.latest['ABC']=dict(status='WAIT',risk=dict(stop=90),price=p,source='synthetic',timestamp=t,expires=t+1)
                s.remember('ABC',t)
            s.save()
            s.db.close()
            s=continuity.Store(root,'a'*40,cost_cycle.Monitor())
            self.assertIn('%2.0',s.recall('ABC'))
            self.assertEqual(len(s.memory['ABC']),1)
            s.db.close()
