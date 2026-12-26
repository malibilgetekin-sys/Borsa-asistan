import unittest,os,time,json
from types import SimpleNamespace
from unittest.mock import patch,Mock
import explain,server
import test_gateway_http_e2e as http

class Evidence(unittest.TestCase):
    def test_model_safety(self):
        for name in ('tinyllama:latest','qwen3:0.6b','aa-cloud'):
            self.assertFalse(explain.eligible(name,'a'*64))
        for digest in explain.BLOCKED:self.assertFalse(explain.eligible('alias',digest))
        for t in ('ABC kesin yükselir','Kaydına göre [2]\nKoşullar değişebilir.',
                  'Kaydına göre [0]\nKaydına göre [0]\nKoşullar değişebilir.'):
            with self.assertRaises(ValueError):explain.citations(dict(model='m',done=True,response=json.dumps(dict(metin=t))),'m',1)

    def test_scope(self):
        n=int(time.time()*1000)
        outside=dict(ratio=3,price=5,scenario_stop=4,scenario_target=8,reason='örnek',
                     provider_verified=True,evidence_ms=n,expires_ms=n+1000)
        b=dict(source='TEST',ts=n,expires=n+1000,leaders=[dict(code='K',net=25)],usable=False,tested=0)
        store=SimpleNamespace(outside={'FX0575':outside},performance=lambda:'FX0575 5 dk 1/2')
        args=['FX0575 kurum ve geçmiş başarı',n,{},['FX%04d'%i for i in range(576)],
              {'FX0575':dict(source='TEST',last=5,volume=8,exchange_ts_ms=n)},[],{'FX0575':b},store,2000]
        opened=dict(provider_connected=True,session='OPEN')
        lines=str(explain.context(*args,opened))
        for word in ('1/2','Getiri/risk','net +25','hacim 8','teyidi yetersiz'):self.assertIn(word,lines)
        self.assertNotIn('Getiri/risk',str(explain.context(*args,dict(opened,session='CLOSED'))))
        args[1]=n+3000
        self.assertNotIn('net +25',str(explain.context(*args,opened)))

    def test_plan_and_fallback(self):
        n=int(time.time()*1000)
        plan=dict(sell_lots=10,buy_lots=11,gain_lots=1,extra=5,advantage=2,effective_cost=10,accounting_cost=12)
        live=dict(timestamp=n,expires=n+5000,risk=dict(stop=7,previous=6,target=15),status='İZLE',reason='Zirve',scenarios=[plan])
        m=SimpleNamespace(rows={'ABC':dict(lot=15,cost=12)},latest={'ABC':live})
        with patch.dict(os.environ,BIST_LOCAL_OLLAMA='tinyllama'),patch('explain.http.client.HTTPConnection') as client:
            text=explain.answer('ABC maliyet',m,'',n)['text']
            client.assert_not_called()
            for word in ('6 → 7','artış 1 lot','10.0000','12.0000','Gerçekleşmemiş'):self.assertIn(word,text)
            with patch('explain.time.time',return_value=n/1000+6):
                self.assertNotIn('artış',explain.answer('ABC',m,'',n)['text'])

class API(unittest.TestCase):
    setUp=http.GatewayHTTPTests.setUp
    tearDown=http.GatewayHTTPTests.tearDown
    request=http.GatewayHTTPTests.request
    def test_private(self):
        key='a'*40
        with patch.dict(os.environ,BIST_VAULT_TOKEN=key,BIST_LOCAL_OLLAMA=''),patch.object(server._cost,'rows',{'ABC':dict(lot=7,cost=12)}):
            path='/v1/assistant'
            self.assertEqual(self.request('POST',path,'client-test',dict(question='ABC'))[0],401)
            status,r=self.request('POST',path,key,dict(question='ABC kaç lot?'))
            self.assertEqual(status,200)
            self.assertFalse(r['model'])
            self.assertIn('7 lot',r['text'])

    def test_stale_fallback(self):
        key='f'*40
        with patch.dict(os.environ,BIST_VAULT_TOKEN=key), \
             patch.object(explain,'context',side_effect=[[('ABC 14 TL',None)],[]]), \
             patch.object(explain,'answer',return_value=dict(model=False,text='ABC 14 TL')):
            status,r=self.request('POST','/v1/assistant',key,dict(question='ABC fiyat'))
            self.assertEqual(status,200)
            self.assertNotIn('14 TL',r['text'])
            self.assertIn('geçersiz',r['text'])

    def test_disconnect_during_inference(self):
        key='c'*40
        def interrupted(*args):
            server._generation+=1
            return dict(model=True,text='stale')
        with patch.dict(os.environ,BIST_VAULT_TOKEN=key),patch.object(server,'_generation',0),patch.object(explain,'answer',side_effect=interrupted):
            status,r=self.request('POST','/v1/assistant',key,dict(question='Fırsat?'))
            self.assertEqual(status,200)
            self.assertFalse(r['model'])
            self.assertNotIn('stale',r['text'])

class StaleEvidence(unittest.TestCase):
    def test_disconnect_before_publication(self):
        def scan():
            server._generation+=1
            return dict(observed_ms=time.time_ns()//1000000,covered=1,universe_size=1,
                        buy_pressure=[],sell_pressure=[],provider_verified=False,candidates={})
        with patch.object(server,'_generation',0),patch.object(server,'current_scan',scan), \
             patch.object(server,'_history',[]),patch.object(server,'outside_alerts') as alerts:
            with self.assertRaises(ValueError):server.record_scan()
            self.assertFalse(server._history)
            alerts.assert_not_called()

    def test_changed_quote(self):
        row=dict(source='TEST',ratio=3,price=5,scenario_stop=4,scenario_target=8,
                 reason='örnek',provider_verified=True,evidence_ms=100,expires_ms=200)
        store=SimpleNamespace(outside={'ABC':row})
        for changes in [dict(ask=6),dict(source='OTHER'),dict(exchange_ts_ms=101),{}]:
            q=dict(dict(source='TEST',last=5,ask=5,volume=10,exchange_ts_ms=100),**changes)
            facts=explain.context('ABC fırsat',110,{},['ABC'],{'ABC':q},[],{},store,50,
                                  dict(provider_connected=True,session='OPEN'))
            self.assertEqual('Getiri/risk' in str(facts),not changes)
