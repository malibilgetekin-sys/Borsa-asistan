import base64,json,os,tempfile,unittest,time
from unittest.mock import patch
from pathlib import Path
import continuity,cost_cycle,explain
import test_accept18


class Persistent(unittest.TestCase):
    def setUp(self):
        from test_catalog import fixture
        fixture(self)
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=temp.name
        self.now=time.time_ns()//1000000
        self.watch=dict(ticks=3,buy=.0009,sell=.0009,cash=50000,rows=[dict(code='ABC',lot=1000,cost=105,charges=94.5)])
        self.restart()

    def restart(self):
        if hasattr(self,'s'):self.s.db.close()
        self.m=cost_cycle.Monitor()
        self.s=continuity.Store(self.root,'z'*44,self.m)

    def tearDown(self):
        self.s.db.close()

    def write(self,base=''):
        blob=base64.b64encode(b'BST1'+os.urandom(80)).decode()
        return self.s.sync(dict(op='store',base=base,data=blob,watch=self.watch),self.now)

    def test_failed_sync_restores_candidates(self):
        self.s.outside={'ABC':dict(price=10)}
        with patch.object(self.s,'save',side_effect=OSError()):
            with self.assertRaises(OSError):self.write()
        self.assertEqual(self.s.outside,{'ABC':dict(price=10)})
        self.assertFalse(self.m.rows)
        self.assertEqual(self.write()[0],200)
        self.assertFalse(self.s.outside)

    def test_roundtrip(self):
        status,book=self.write()
        self.assertEqual(status,200)
        self.restart()
        self.assertEqual(self.s.sync(dict(op='read'),self.now),(200,book))
        self.assertEqual(self.write()[0],409)
        self.assertEqual(self.write(book['revision'])[0],200)
        self.assertNotIn(b'ABC',(Path(self.root)/'watch.sqlite').read_bytes())
        self.assertGreater(self.m.until,self.now+365*86400000)

    def test_reentry_restart(self):
        self.write()
        case=test_accept18.Acceptance()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.m=self.m
        scenario=case.tick(100)
        self.assertEqual(scenario['scenarios'][0]['gain_lots'],2)
        self.s.save()
        self.restart()
        case.m=self.m
        self.assertFalse(self.m.latest)
        self.assertEqual(self.m.stops['ABC']['stop'],94)
        self.assertEqual(case.tick(101,True)['status'],'İPTAL')
        self.s.save()
        self.restart()
        case.m=self.m
        self.assertEqual(case.tick(98.2,True)['status'],'YENİDEN ALIM İZLE')
        self.assertEqual(case.tick(95.3)['status'],'NEAR_STOP')
        self.s.save()
        self.restart()
        case.m=self.m
        self.assertEqual(case.tick(93)['status'],'STOP')

    def test_outbox(self):
        now=self.now
        self.s.enqueue('old','expired',now+5,now)
        self.s.enqueue('near','risk',now+3000,now,0,'ABC','NEAR_STOP')
        self.s.save()
        self.restart()
        self.assertIsNone(self.s.take(now+10))
        self.m.latest['ABC']=dict(status='NEAR_STOP',expires=now+3000)
        self.assertEqual(self.s.take(now+20),('near','risk'))
        self.s.ack('near',False,now+30)
        self.assertIsNone(self.s.take(now+40))
        self.assertEqual(self.s.take(now+600),('near','risk'))
        self.s.ack('near',True,now+601)
        self.restart()
        self.s.enqueue('near','risk',now+3000,now+602)
        self.assertFalse(self.s.queue)

    def test_late_delivery_cannot_consume_new_alarm(self):
        now=self.now
        self.m.latest['ABC']=dict(status='NEAR_STOP',expires=now+3000)
        self.s.enqueue('a','old',now+3000,now,0,'ABC','NEAR_STOP')
        self.assertEqual(self.s.take(now),('a','old'))
        delivery=self.s.queue['a'].copy()
        self.m.latest['ABC']['status']='STOP'
        self.s.enqueue('a','critical',now+3000,now+1,0,'ABC','STOP')
        self.s.ack('a',True,now+2,delivery)
        self.assertEqual(self.s.take(now+3),('a','critical'))

    def test_phases(self):
        self.write()
        for i,(connection,phase) in enumerate([('CONNECTED','CLOSED'),('CONNECTED','OPEN'),('TIMEOUT','UNKNOWN'),('CONNECTED','OPEN'),('CONNECTED','CLOSED')]):
            self.s.phase(dict(connection=connection,session=phase),self.now+i,True)
        self.assertIn('sonrası',self.s.session['summary'])
        self.assertEqual(len(self.s.queue),4)

    def test_model(self):
        self.write()
        with patch.dict(os.environ,BIST_LOCAL_OLLAMA='fixture',BIST_MODEL_SHA256='a'*64,BIST_AI_ACCEPTED=explain.VERSION+'@'+'a'*64),patch('explain.http.client.HTTPConnection') as client:
            res=client.return_value.getresponse.return_value
            res.status=200
            tags=json.dumps(dict(models=[dict(name='fixture',digest='a'*64)])).encode()
            answer=json.dumps(dict(done=True,model='fixture',response=json.dumps({'metin':'Kaydına göre [0]\nKoşullar değişebilir.'}))).encode()
            injected=json.dumps(dict(done=True,model='fixture',response='{"metin":"BUY","fake":true}')).encode()
            res.read.side_effect=[tags,answer,tags,injected,tags,b'{}']
            result=explain.answer('ABC',self.m,'',self.now)
            self.assertTrue(result['model'])
            self.assertTrue(explain.recently_verified())
            self.assertNotIn('BUY',result['text'])

            self.assertFalse(explain.answer('ABC',self.m,'',self.now)['model'])
            self.assertFalse(explain.recently_verified())
            self.assertFalse(explain.answer('ABC',self.m,'',self.now)['model'])
            client.return_value.request.side_effect=TimeoutError()
            self.assertFalse(explain.answer('ABC',self.m,'',self.now)['model'])

    def test_rotation(self):
        import push
        with patch.dict(os.environ,FCM_PROJECT_ID='fixture',FCM_APP_ID='1:123:android:abc',FCM_SENDER_ID='123',
                        FCM_ANDROID_KEY='x'*30,FCM_ANDROID_PACKAGE='com.kisiselborsa.asistani.migration',
                        FCM_DEVICE_FILE=self.root+'/device'):
            d=dict(project='fixture',package='com.kisiselborsa.asistani.migration',token='x'*60)
            push.register(d)
            push.renew(dict(d,token='y'*60,previous=d['token']))
            push.renew(dict(d,token='y'*60,previous=d['token']))
            self.assertRaises(ValueError,push.renew,dict(d,token='z'*60,previous=d['token']))
            self.assertEqual((Path(self.root)/'device').read_text(),'y'*60)

    def test_opportunity_after_restart(self):
        from opportunity_alerts import Alerts
        self.write()
        self.s.outside={'XYZ':dict(price=100,expires_ms=self.now+3000)}
        self.s.general('XYZ','alert',self.now+3000,self.now)
        self.restart()
        self.assertIsNone(self.s.take(self.now+100))
        self.s.outside={'XYZ':dict(price=100,expires_ms=self.now+1000)}
        self.assertEqual(self.s.take(self.now+200)[1],'alert')

    def test_sector_peers(self):
        from research import Research
        r=Research()
        for i,code in enumerate(('ABC','DEF','GHI','JKL')):
            r.ingest(dict(symbol=code,kind='financial',period_ms=self.now-1000,available_ms=self.now,months=3,
                    sector_type='bank',source='TEST',sector='Bank',currency='TRY',revenue=100,income=5,
                    debt=2,equity=50,cash=12,operating_cash=20,capex=6,inflation_adjusted=False,
                    nonperforming_loans=i+1,gross_loans=100),self.now)
        self.assertAlmostEqual(r.report('ABC',self.now)['financial']['sector_gap'],-2)
