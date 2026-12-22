import unittest
import ai_events
import alarms


class Events(unittest.TestCase):
    def setUp(self):
        self.gate=ai_events.Admission()
        self.base=dict(source='TEST',timestamp=100,expires=6000,status='BEKLE',
                       broker_context=dict(code='BofA',ts=100,expires=500,net=20))
        self.changed=dict(self.base,timestamp=200,status='İZLE',scenarios=[dict(gain_lots=1)],
                          risk=dict(stop=10,previous=9),
                          broker_context=dict(code='BofA',ts=200,expires=600,net=-10))

    def reserve(self,kind='question',revision=1,now=200,opened=True):
        return self.gate.reserve(kind,'ABC',revision,now,6000,verified=True,
                                 connected=True,opened=opened)

    def test_changes_and_silence(self):
        self.assertEqual(ai_events.material_changes(self.base,self.changed,201),
                         (('stop_change',10),('cycle','İZLE'),('broker_turn',('BofA',False))))
        for status in ('STOP','NEAR_STOP'):
            self.assertFalse(ai_events.material_changes(self.base,dict(self.changed,status=status),201))
        for t in (199,6000):
            self.assertFalse(ai_events.material_changes(self.base,self.changed,t))
        self.assertFalse(ai_events.material_changes(self.changed,self.changed,201))
        self.assertFalse(self.reserve('cycle',opened=False))

    def test_no_duplicate_and_no_blocking_alerts(self):
        t=self.reserve('opportunity')
        self.assertIsNotNone(t)
        self.assertIsNone(self.reserve())
        for p,expected in [(10,'NEAR_STOP'),(8,'STOP')]:
            self.assertEqual(alarms.evaluate(p,9.97,12,(9.99,9.98,9.97),9,
                                             fresh=True,continuous=True),expected)
        self.assertTrue(self.gate.finish(t,1,205,status=200,validated=True))
        self.assertIsNone(self.reserve('opportunity',now=206))
        self.assertIsNotNone(self.reserve('opportunity',2,207))

    def test_quota_and_stale_results(self):
        for revision,finish,status in [(2,201,200),(1,3200,200),(1,500,503),(1,500,429)]:
            self.setUp()
            self.assertFalse(self.gate.finish(self.reserve(),revision,finish,status=status,validated=True))
        self.assertIsNone(self.reserve('cycle',2,510))
