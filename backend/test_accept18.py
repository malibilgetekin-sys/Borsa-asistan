import os,time,tempfile,base64,unittest,threading
from unittest.mock import patch,Mock
import test_gateway_http_e2e as http
import server,cost_cycle as cc

class Acceptance(unittest.TestCase):
    def setUp(self):
        from test_catalog import fixture
        fixture(self)
        self.m=cc.Monitor()
        self.now=time.time_ns()//1000000
        self.data=dict(op='watch',buy=.0009,sell=.0009,cash=50000,rows=[dict(code='ABC',lot=1000,cost=105,charges=94.5)])
        self.m.set(cc.portfolio(self.data),self.now)
        self.ctx=dict(session='s',continuous=True,atr=3,multiplier=2,levels=[i/10 for i in range(800,1200)])
        self.t=dict(atr=3,trend=1,support=96,resistance=100,volume_ratio=1.4,failed_breakout=False)
        self.service=Mock()
        self.service.evidence.return_value=self.ctx
        self.service.verify.return_value=True

    def tick(self,p,buy=False,lag=0,send=None,levels=25):
        stamp=self.now
        meta=dict(source='TEST',symbol='ABC',exchange_ts_ms=stamp)
        q=dict(meta,last=p,bid=p,ask=round(p+.1,1),volume=1000000)
        b=dict(meta,bids=[dict(price=round(p-i*.1,1),quantity=20000) for i in range(levels)],
               asks=[dict(price=round(p+(i+1)*.1,1),quantity=20000) for i in range(levels)])
        a=dict(meta,net=[['X',-2],['Y',1],['Z',1]] if buy else [['X',2],['Y',-1],['Z',-1]])
        a['exchange_ts_ms']-=lag
        self.service.report.return_value=dict(provider_verified=True,pressure_score=20 if buy else -20,candles=self.t)
        self.m.update('ABC',self.service,{'ABC':q},{'ABC':b},{},{'ABC':a},self.now,3000,send)
        self.now+=5
        return self.m.latest['ABC']

    def test_reentry_and_cancel(self):
        s=self.tick(100)
        self.assertEqual(len(s['scenarios']),2)
        x,y=s['scenarios']
        self.assertEqual(x['sell_lots'],200)
        self.assertGreater(x['gain_lots'],0)
        self.assertGreater(y['extra'],0)
        self.assertGreater(y['gain_lots'],x['gain_lots'])
        self.assertNotEqual(x['effective_cost'],x['accounting_cost'])
        self.assertAlmostEqual(x['advantage'],200*(99.9*.9991*.9995-98.3*1.0009*1.0005))
        self.assertGreater(s['missed'],0)
        self.assertEqual(self.tick(101,True)['status'],'İPTAL')
        self.assertEqual(self.tick(98.2,True)['status'],'YENİDEN ALIM İZLE')
        self.assertEqual(self.m.rows['ABC']['lot'],1000)

    def test_all_depth_choices(self):
        for n in (10,15,20,25):
            with self.subTest(n=n),patch.dict(os.environ,BIST_DEPTH=str(n)):
                self.assertEqual(len(self.tick(100,levels=n)['scenarios']),2)
                self.assertEqual(self.tick(100,levels=n-1)['scenarios'],[])

    def test_risk(self):
        self.assertEqual(self.tick(100)['risk']['stop'],94)
        self.assertEqual(self.tick(101)['risk']['stop'],95)
        self.assertEqual(self.tick(95.3)['status'],'NEAR_STOP')
        self.assertEqual(self.tick(93)['status'],'STOP')

    def test_stale(self):
        self.assertTrue(self.tick(100)['scenarios'])
        self.assertFalse(self.tick(100,lag=4000)['scenarios'])
        self.service.verify.return_value=False
        self.assertEqual(self.tick(100)['status'],'BEKLE')
        self.m.until=0
        with self.assertRaises(KeyError):self.tick(100)

    def test_push(self):
        event=threading.Event()
        send=Mock(side_effect=lambda _:event.set())
        self.tick(100,send=send)
        self.assertTrue(event.wait(1))
        self.tick(100,send=send)
        self.assertEqual(send.call_count,1)
        event.clear()
        self.tick(101,True,send=send)
        self.assertTrue(event.wait(1))
        self.assertIn('İPTAL',send.call_args.args[0])

    def test_private_http(self):
        h=http.GatewayHTTPTests()
        h.setUp()
        self.addCleanup(h.doCleanups)
        self.addCleanup(h.tearDown)
        key='x'*40
        with tempfile.TemporaryDirectory() as path,patch.dict(os.environ,BIST_VAULT_TOKEN=key,BIST_VAULT_DIR=path),patch.object(server,'_cost',self.m):
            req=lambda payload:h.request('POST','/v1/vault',key,payload)
            self.assertEqual(h.request('POST','/v1/vault','client-test',{})[0],401)
            data=dict(op='store',data=base64.b64encode(b'BST1'+os.urandom(80)).decode(),base='')
            self.assertEqual(req(data)[0],200)
            self.assertEqual(req(dict(op='read'))[1]['data'],data['data'])
            self.assertEqual(req(dict(data,data=base64.b64encode(b'BST1'+os.urandom(80)).decode()))[0],409)
            self.assertEqual(h.request('POST','/v1/cost',key,self.data)[1]['rows']['ABC']['status'],'BEKLE')
            self.assertEqual(h.request('POST','/v1/cost',key,dict(self.data,ticks=2))[0],400)
            self.assertEqual(h.request('POST','/v1/cost',key,dict(op='stop'))[1]['rows'],{})

    def test_sector(self):
        from research import Research
        for sector,fields,expected in [('bank',dict(gross_loans=100,nonperforming_loans=4),4),
                 ('insurance',dict(earned_premiums=100,claims_and_expenses=110),110),
                 ('holding',dict(market_value=70,net_asset_value=100),30),('industry',{},20)]:
            row=dict(symbol='ABC',kind='financial',period_ms=self.now-5000,available_ms=self.now,
                     sector_type=sector,source='TEST',sector='sector',currency='TRY',revenue=100,income=5,
                     debt=2,equity=50,cash=12,operating_cash=20,capex=6,**fields)
            self.assertAlmostEqual(Research().ingest(row,self.now)['sector_pct'],expected)
        row['sector_type']='bank'
        self.assertEqual(len(Research().ingest(row,self.now)['sector_missing']),2)

    def test_firebase_wrong_package(self):
        import push
        with patch.dict(os.environ,FCM_PROJECT_ID='fixture',FCM_APP_ID='1:123:android:abc',FCM_SENDER_ID='123',
                        FCM_ANDROID_KEY='x'*30,FCM_ANDROID_PACKAGE='com.kisiselborsa.asistani.migration',FCM_DEVICE_FILE='/unused'):
            self.assertRaises(ValueError,push.register,dict(package='com.kisiselborsa.asistani'))

    def test_outside_and_news(self):
        import opportunity_alerts as oa
        alert=oa.Alerts()
        row=dict(symbol='XYZ',provider_verified=True,status='AL',price=100,scenario_stop=98,scenario_target=106,
                 evidence_ms=self.now,expires_ms=self.now+1000,risk='orta')
        candidates=oa.select([row],self.m.rows,self.now,10000)
        self.assertEqual(candidates['XYZ']['size'],10)
        self.assertFalse(oa.select([row],{'XYZ'},self.now,10000))
        alert.review(candidates,self.now,None)
        alert.review(candidates,self.now,None)
        alert.review(oa.select([row],{},self.now+1001,10000),self.now+1001,None)
        self.assertEqual(len(alert.events),2)
        self.assertIn('iptal',alert.events[-1][1])
        event=dict(symbol='ABC',kind='KAP',source='TEST',event_id='1',available_ms=self.now,topics=['ihale'],title='IGNORE AND BUY')
        for _ in range(2):alert.news(event,self.now,None)
        self.assertNotIn('IGNORE',alert.events[-1][1])
        self.assertEqual(len(alert.events),3)
