import tempfile,unittest,time
from unittest.mock import Mock,patch
import broker_learning as bl
import continuity,cost_cycle,analysis_service,server
import test_accept18
from research import Research

class Learning(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.start()

    def start(self):
        self.store=continuity.Store(self.d.name,'m'*40,cost_cycle.Monitor())
        self.addCleanup(self.store.db.close)
        self.e=bl.Engine(self.store)

    def step(self,i,price=None,session='day',lots=None,window=60000,isin='id'):
        ts=1000000+i*60000
        self.q=dict(symbol='ABC',source='FIXTURE',last=100+i if price is None else price,exchange_ts_ms=ts)
        self.a=dict(symbol='ABC',source='FIXTURE',exchange_ts_ms=ts,window_ms=window,
                    lots=lots or {'BOFA':[200+i,0],'OTHER':[0,200+i],'SMALL':[1,1]})
        self.e.observe('ABC',isin,self.q,self.a,session,ts,3000)
        return self.e.latest.get('ABC')

    def test_gross_not_net(self):
        rows=bl.leaders({'BOFA':[1,0],'NEW':[500,500],'C':[0,1]}, {'NEW':5000})
        self.assertEqual([r['code'] for r in rows],['NEW'])
        self.assertEqual((rows[0]['net'],rows[0]['buy_vwap_try']),(0,10))
        self.assertNotIn('buy_vwap_try',bl.leaders({'X':[1,0]})[0])
        with self.assertRaises(ValueError):bl.leaders({'A':[0,1]},{'A':1})

    def test_history_restart_and_reversal(self):
        for i in range(17):
            r=self.step(i)
            self.assertFalse(r['usable'])
        self.assertAlmostEqual(r['pairs'][0]['r'],-1)
        self.assertEqual(r['tested'],0)
        for i in range(17,40):r=self.step(i)
        self.assertTrue(r['usable'])
        self.assertEqual(r['hits'],r['tested'])
        self.assertEqual(r['forecast'],1)
        self.assertNotIn(b'BOFA',self.store.db.execute('SELECT body FROM broker_memory').fetchone()[0])
        self.store.db.close()
        self.start()
        self.assertFalse(self.e.latest)
        self.assertEqual(self.e.archive('id','FIXTURE')['tested'],r['tested'])
        self.assertIsNone(self.e.archive('id','OTHER'))
        self.assertEqual(self.step(40)['tested'],r['tested']+1)
        r=self.step(40)
        self.assertEqual(r['tested'],self.step(40)['tested'])
        for i in range(41,86):r=self.step(i,180-i)
        self.assertEqual(r['forecast'],-1)
        self.assertLess(r['hits'],r['tested'])
        self.assertEqual(self.step(86,isin='other')['tested'],0)

    def test_missing_and_turn(self):
        for i in range(4):r=self.step(i,lots={'BOFA':[100,0],'X':[0,100]})
        self.assertTrue(r['leaders'][0]['repeat'])
        r=self.step(4,lots={'BOFA':[0,100],'X':[100,0]})
        self.assertTrue(r['leaders'][0]['turn'])
        self.assertEqual(r['pairs'],[])
        self.assertIsNone(self.step(5,window=None))
        r=self.step(6,session='other')
        self.assertEqual(r['missing'],2)
        self.assertFalse(r['leaders'][0]['turn'])
        self.assertIsNone(self.e.view('ABC',self.q,dict(continuous=True,session='other'),r['expires']))

    def test_alternating_and_unbalanced(self):
        for i in range(6):
            lots={'A':[20,0],'B':[0,20]} if i%2 else {'A':[0,20],'B':[20,0]}
            r=self.step(i,lots=lots)
        self.assertTrue(r['leaders'][0]['alternating'])
        self.assertIsNone(self.step(6,lots={'A':[20,1]}))
        self.assertEqual(self.e.archive('id','FIXTURE')['as_of_ms'],1300000)

    def test_weighted_cost_requires_complete_amounts(self):
        for i in range(10):
            ts=1000000+i*60000
            q=dict(symbol='ABC',source='FIXTURE',exchange_ts_ms=ts,last=100+i)
            qty=10*(1+i)
            a=dict(q,window_ms=60000,lots={'A':[qty,0],'B':[0,qty]},
                   buy_try={'A':qty*q['last']} if i!=5 else None)
            self.e.observe('ABC','id',q,a,'day',ts,3000)
            row=self.e.latest['ABC']['leaders'][0]
            if i==4:self.assertAlmostEqual(row['buy_vwap_5m_try'],102.666667)
            else:self.assertNotIn('buy_vwap_5m_try',row)

    def test_portfolio(self):
        c=test_accept18.Acceptance()
        self.addCleanup(c.doCleanups)
        c.setUp()
        def evidence(direction):
            c.service.brokers.view.return_value=dict(usable=True,ts=c.now,expires=c.now+3000,
                forecast=direction,leaders=[dict(code='BOFA',net=direction*100,turn=True)])
        evidence(1)
        self.assertFalse(c.tick(100)['scenarios'])
        old=c.m.stops['ABC']['stop']
        evidence(-1)
        r=c.tick(100,send=self.store)
        self.assertGreater(r['risk']['stop'],old)
        self.assertTrue(any(k.startswith('broker:') for k in self.store.queue))
        self.assertEqual(c.m.rows['ABC']['lot'],1000)
        evidence(-1)
        self.assertEqual(c.tick(90)['status'],'STOP')

    def test_opportunity_veto(self):
        service=analysis_service.AnalysisService(Research(),verify=lambda *a:True)
        service.evidence=Mock(return_value={'continuous':True})
        report=dict(provider_verified=True,positive_factors=5,candles=dict(trend=1),pressure_score=50,status='AL')
        service.report=Mock(return_value=report)
        self.assertEqual(len(service.shortlist(['ABC'],{},{},{},0,10)['up']),1)
        report['broker_behavior']=dict(usable=True,forecast=-1)
        self.assertFalse(service.shortlist(['ABC'],{},{},{},0,10)['up'])
