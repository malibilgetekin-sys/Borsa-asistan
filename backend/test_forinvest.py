import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock

import forinvest as fi
import feed
from research import Research,DAY
from watchlist import review

NOW=fi.stamp('2026-12-20T20:00:00+03:00')
META={'ABC':dict(currency='TRY',unit=1,sector='Test',calendar_ytd=True)}
def statement(*lines):
    return {'ABC':dict(periods=['2026-9'],statements={'2026-9':list(lines)})}

def financial():
    return dict(balance=statement('TOPLAM KAYNAKLAR=300','TOPLAM YÜKÜMLÜLÜKLER=100',
                'Kısa Vadeli Borçlanmalar=1','Uzun Vadeli Borçlanmaların Kısa Vadeli Kısımları=2',
                'Uzun Vadeli Borçlanmalar=3','Nakit ve Nakit Benzerleri=4'),
                income=statement('Hasılat=100 (100)','DÖNEM KARI/ZARARI=12'),
                cashFlow=statement('İŞLETME FAALİYETLERİNDEN NAKİT AKIŞLARI  =35',
                    'Maddi ve Maddi Olmayan Duran Varlıkların Alımından Kaynaklanan Nakit Çıkışları=5'))

CUST={'_fields':['delta','amount'],'ABC':{
    '2026-12-17T00:00:00+03:00':{'brokers':{'X':[1,45],'Y':[1,15]}},
    '2026-12-18T00:00:00+03:00':{'brokers':{'X':[1,50],'Z':[3,20]}}}}
EVENT=dict(ref='KAP|tr|a',publishDate='2026-12-18T10:00:00+03:00',header='Yeni İş İlişkisi',relatedStock=['ABC'])


class Forinvest(unittest.TestCase):
    def test_mapping(self):
        f=fi.financial(financial(),'ABC',NOW,META)
        self.assertEqual((f['debt'],f['equity'],f['income'],f['capex']),(6,200,12,5))

    def test_period_mismatch(self):
        d=financial()
        d['income']['ABC']['periods']=['2026-6']
        self.assertRaises(ValueError,fi.financial,d,'ABC',NOW,META)

    def test_missing_unit(self):
        self.assertRaises(KeyError,fi.financial,financial(),'ABC',NOW,{})

    def test_kap(self):
        self.assertEqual(len(fi.kap([EVENT,EVENT,dict(EVENT,relatedStock=None)],NOW)),1)
        self.assertEqual(fi.kap([EVENT],NOW-5*DAY),[])

    def test_custody(self):
        store=Research()
        store.ingest(fi.custody(CUST,'ABC',NOW),NOW)
        self.assertEqual(store.report('ABC',NOW)['custody']['changes'],[['X',5]])
        self.assertNotIn('custody',store.report('ABC',NOW+9*DAY))

    def test_no_fallback(self):
        with patch.dict(os.environ,BIST_EXPECTED_COUNT='576',BIST_SYMBOLS='ABC',BIST_UNIVERSE_FILE=''):
            self.assertRaises(ValueError,feed.universe,NOW)

    def test_cache_rotation(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,FI_METADATA=td+'/meta',FI_CACHE=td,FI_TOKEN_FILE='',FI_BATCH='5'):
            Path(td,'meta').write_text(json.dumps(META))
            Path(td,'kap.json').write_text(json.dumps([EVENT]))
            for kind,data in [('financial',financial()),('takas',CUST)]:
                Path(td,'ABC.'+kind+'.json').write_text(json.dumps(dict(source='FORINVEST',kind=kind,observed_ms=NOW,data=data)))
            collector=fi.Collector()
            store=Research()
            symbols=['ABC']+['FX'+str(i) for i in range(575)]
            collector.cycle(symbols,lambda r:store.ingest(r[1],NOW),NOW)
            report=review(store,symbols,NOW)
            self.assertEqual(report['universe_size'],576)
            self.assertEqual(report['coverage'],dict(financial=1,kap=1,custody=1,combined=1))
            self.assertEqual(report['research'][0]['increased'],1)

    def test_no_order_tool(self):
        self.assertRaises(ValueError,fi.Client.__new__(fi.Client).read,'order')

    @patch('forinvest.HTTPSConnection')
    def test_mcp(self,connection):
        response=connection.return_value.getresponse.return_value
        response.getheader.return_value='application/json'
        response.status=200
        response.read.side_effect=[b'{"id":1,"result":{}}',b'{"id":3,"result":{"structuredContent":{"result":[]}}}']
        client=fi.Client('local-test')
        self.assertEqual(client.read('news',source='KAP'),[])
        response.status=429
        response.getheader.side_effect=lambda k:'60' if k=='Retry-After' else None
        with self.assertRaises(fi.QuotaExceeded) as error:
            client.read('marketData')
        self.assertEqual(error.exception.seconds,60)
        response.status=401
        self.assertRaises(ValueError,client.read,'news')

    def test_576_coverage(self):
        rows=Research()
        symbols=['FX%03d'%i for i in range(576)]
        f=fi.financial(financial(),'ABC',NOW,META)
        c=fi.custody(CUST,'ABC',NOW)
        k=fi.kap([EVENT],NOW)[0]
        for s in symbols:
            for record in (f,c,k):
                rows.ingest(dict(record,symbol=s),NOW)
        result=review(rows,symbols,NOW)
        self.assertEqual(result['coverage'],dict(financial=576,custody=576,kap=576,combined=576))
        self.assertEqual(len(result['research']),576)
        self.assertEqual(review(rows,symbols,NOW+8*DAY)['research'],[])

    def test_stop_to_phone_mock(self):
        from analysis_service import AnalysisService
        from notify import deliver
        from position_state import PositionState
        store=Research()
        base=dict(symbol='ABC',source='TEST',available_ms=NOW)
        store.ingest(dict(base,kind='candles',bars=[[NOW-i*DAY,100,101,99,100,100] for i in range(40,0,-1)]),NOW)
        store.ingest(dict(base,kind='context',continuous=True,session='S',multiplier=1.5,levels=list(range(80,121))),NOW)
        with tempfile.TemporaryDirectory() as d:
            path=d+'/plans.db'
            state=PositionState(path)
            try:
                state.add('test','ABC',90,100,115)
                service=AnalysisService(store,path)
                q=dict(symbol='ABC',source='TEST',exchange_ts_ms=NOW,status='LIVE',last=101)
                self.assertEqual(service.on_quote(q,NOW,3000),[])
                service.verify=Mock(return_value=True)
                event=service.on_quote(q,NOW,3000)[0][1]
                self.assertEqual((event['stop'],event['ticks_to_stop']),(98,3))
                send=Mock()
                self.assertTrue(deliver(state.db,NOW,send))
                self.assertFalse(deliver(state.db,NOW+1,send))
                send.assert_called_once()
                service.on_quote(dict(q,last=97,exchange_ts_ms=NOW+10),NOW+10,3000)
                self.assertTrue(deliver(state.db,NOW+11,send))
                self.assertEqual(send.call_count,2)
            finally:
                state.close()

class Inventory(unittest.TestCase):
    def test_read_only_inventory(self):
        c=object.__new__(fi.Client)
        c.request=Mock(side_effect=[dict(tools=[dict(name='news',inputSchema=dict(properties=dict(last=dict(type='integer',maximum=50,example='private'))))],nextCursor='a'),dict(tools=[])])
        self.assertEqual(c.inventory(),{'news':{'last':{'type':'integer','maximum':50}}})
        self.assertEqual([x.args[0] for x in c.request.call_args_list],['tools/list']*2)
        c.request=Mock(return_value=dict(tools=[],nextCursor='loop'))
        with self.assertRaises(ValueError):c.inventory()
