import unittest
from decision_gate import evaluate

class GateTest(unittest.TestCase):
    def setUp(self):
        self.now=1000000000000
        base=dict(symbol='TEST',verified=True,available_ts_ms=self.now)
        self.t=dict(base,session='A',eligible=True)
        self.f=dict(base,equity=100)
        self.o=dict(base,session='A',continuous=True,pressure_score=50)
    def result(self): return evaluate('TEST',self.t,self.f,self.o,self.now)['status']
    def test_pass(self): self.assertEqual(self.result(),'RESEARCH_CANDIDATE')
    def test_symbol(self): self.f['symbol']='OTHER'; self.assertEqual(self.result(),'WAIT')
    def test_future(self): self.f['available_ts_ms']+=1; self.assertEqual(self.result(),'WAIT')
    def test_stale(self): self.o['available_ts_ms']-=3001; self.assertEqual(self.result(),'WAIT')
    def test_unverified(self): self.t['verified']=False; self.assertEqual(self.result(),'WAIT')
    def test_session(self): self.o['session']='B'; self.assertEqual(self.result(),'WAIT')
    def test_equity(self): self.f['equity']=-1; self.assertEqual(self.result(),'WAIT')
    def test_flow(self): self.o['pressure_score']=float('nan'); self.assertEqual(self.result(),'WAIT')
    def test_halt(self): self.o['continuous']=False; self.assertEqual(self.result(),'WAIT')
