import tempfile
import unittest
from research import Research, DAY, technical
from analysis_service import AnalysisService, decide
from plans import apply
from position_state import PositionState

NOW=20000*DAY
BASE=dict(symbol='ABC',source='TEST',available_ms=NOW)
FUND=dict(BASE,kind='financial',period_ms=NOW-DAY,sector='Metal',currency='TRY',
          revenue=100,income=10,operating_cash=12,capex=3,cash=7,debt=17,equity=24)
BARS=[[NOW-i*DAY,100,101,99,100,1000] for i in range(40,0,-1)]
CTX=dict(BASE,kind='context',continuous=True,session='A',levels=list(range(50,150)),multiplier=2)
QUOTE=dict(symbol='ABC',source='TEST',status='LIVE',bid=99.9,ask=100,last=100,exchange_ts_ms=NOW)


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.data=Research()

    def ingest(self,row):
        return self.data.ingest(row,NOW)

    def test_ratios(self):
        r=self.ingest(FUND)
        self.assertEqual((r['margin'],r['net_debt'],r['free_cash']),(10,10,9))

    def test_sector(self):
        self.ingest(FUND)
        for symbol,income in [('AA',7),('BB',11),('CC',13),('DD',80)]:
            self.ingest(dict(FUND,symbol=symbol,income=income,sector='Other' if symbol=='DD' else 'Metal'))
        self.assertEqual(self.data.report('ABC',NOW)['financial']['median_margin'],11)

    def test_no_lookahead(self):
        self.assertRaises(ValueError,self.ingest,dict(FUND,available_ms=NOW+1))

    def test_old_statement(self):
        self.ingest(FUND)
        self.assertNotIn('financial',self.data.report('ABC',NOW+181*DAY))

    def test_mixed_units(self):
        self.assertRaises(ValueError,self.ingest,dict(FUND,currency='USD'))

    def test_no_false_numeric(self):
        for value in [True,None,float('nan'),float('inf'),0,-1]:
            self.assertRaises(ValueError,self.ingest,dict(FUND,revenue=value))

    def test_report_as_known_and_news_burst(self):
        self.ingest(dict(BASE,kind='candles',bars=BARS))
        self.assertNotIn('candles',self.data.report('ABC',NOW-1))
        self.ingest(dict(BASE,kind='KAP',title='İşlem durdurma',event_id='K',available_ms=NOW-100))
        for i in range(15):
            self.ingest(dict(BASE,kind='ECONOMY',symbol='ALL',title='Faiz',event_id=str(i)))
        result=self.data.report('ABC',NOW)
        self.assertEqual(result['event_count'],16)
        self.assertEqual(result['risk_headline_count'],1)
        self.assertEqual(len(result['events']),10)
        self.assertEqual(result['events'][-1]['event_id'],'K')
        self.assertEqual(result['status'],'BEKLE')

    def test_events(self):
        event=dict(BASE,kind='KAP',title='Kayıt',event_id='1')
        self.ingest(event)
        self.ingest(event)
        self.ingest(dict(event,kind='ECONOMY',symbol='ALL'))
        self.assertEqual(len(self.data.report('ABC',NOW)['events']),2)
        self.assertEqual(len(self.data.report('XYZ',NOW)['events']),1)
        self.assertRaises(ValueError,self.ingest,dict(event,title='Conflict'))

    def test_distribution(self):
        for kind in ('AKDE','AKD'):
            self.assertEqual(self.ingest(dict(BASE,kind=kind,entries=[['X',2],['Y',-5]]))['entries'][0][0],'Y')
        self.assertRaises(ValueError,self.ingest,dict(BASE,kind='MKK',entries=[['X',-1]]))
        self.assertRaises(ValueError,self.ingest,dict(BASE,kind='AKD',entries=[['X',2],['X',9]]))

    def test_bars(self):
        self.assertEqual(technical(BARS,NOW)['atr'],2)
        self.assertTrue(technical(BARS[:-1]+[[NOW-DAY,100,102,100,100,1]],NOW)['failed_breakout'])
        self.assertTrue(technical(BARS[:-1]+[[NOW-DAY,100,101,98,101,1500]],NOW)['bottom_reversal'])

    def test_bad_bars(self):
        for bars in [BARS[::-1],BARS[:10],BARS+[BARS[-1]],BARS+[[NOW,100,89,90,100,20]]]:
            self.assertRaises(ValueError,technical,bars,NOW)

    def test_closed_session(self):
        self.ingest(dict(BASE,kind='candles',bars=BARS))
        self.ingest(dict(CTX,continuous=False))
        self.assertIsNone(self.data.context('ABC','TEST',NOW,3000))

    def test_context(self):
        self.ingest(dict(BASE,kind='candles',bars=BARS))
        self.ingest(CTX)
        self.assertIsNone(self.data.context('ABC','OTHER',NOW,3000))
        self.assertIsNone(self.data.context('ABC','TEST',NOW+3001,3000))
        self.assertEqual(self.data.context('ABC','TEST',NOW,3000)['atr'],2)

    def test_no_trust_from_wire(self):
        self.ingest(dict(FUND,verified=True))
        self.assertFalse(self.data.report('ABC',NOW)['provider_verified'])

    def test_spiking_depth(self):
        service=AnalysisService(self.data)
        book=dict(symbol='ABC',source='TEST',exchange_ts_ms=NOW,bids=[dict(quantity=20)],asks=[dict(quantity=10)])
        service.remember_book(book,dict(book,exchange_ts_ms=NOW-500))
        self.assertTrue(service.stable('ABC',book,NOW,3000,10))
        self.assertFalse(service.stable('ABC',dict(book,bids=[dict(quantity=200)]),NOW,3000,10))
        self.assertFalse(service.stable('ABC',book,NOW,3000,-10))

    def test_decision_scenarios(self):
        t=dict(source='TEST',sma20=95,trend=1,atr=2,volume_ratio=1.5,failed_breakout=False)
        report=dict(candles=t,financial=self.ingest(FUND))
        def status(held=False,verified=True,score=70):
            return decide(report,QUOTE,dict(source='TEST',pressure_score=score),CTX,held,verified)['status']
        self.assertEqual(status(verified=False),'BEKLE')
        self.assertEqual(status(),'AL')
        self.assertEqual(status(True),'TUT')
        t.update(trend=-1,sma20=110)
        self.assertEqual(status(True,True,-50),'SAT')
        t.update(failed_breakout=True)
        self.assertEqual(status(),'UZAK DUR')

    def test_monitoring(self):
        with tempfile.TemporaryDirectory() as root:
            path=root+'/plans.db'
            state=PositionState(path)
            self.addCleanup(state.close)
            apply(state,dict(id='A',action='add',symbol='ABC',stop=97,high=101,target=110),NOW)
            self.ingest(CTX)
            self.ingest(dict(BASE,kind='candles',bars=BARS))
            service=AnalysisService(self.data,path)
            self.assertEqual(service.on_quote(QUOTE,NOW,3000),[])
            service.verify=lambda *args:True
            service.on_quote(QUOTE,NOW,3000)
            self.assertEqual(state.history('A'),[(NOW,'NEAR_STOP')])
            report=service.report("ABC",{}, {}, {},NOW+2,3000)
            self.assertEqual(report["status"],"BEKLE")
            self.assertNotIn("teyit",report["reason"])
            sale=dict(action='confirm_exit',id='A',ts=NOW+2,price=97,target=110,stop=92,lots=2,buy=.001,sell=.001)
            self.assertRaises(ValueError,apply,state,sale,NOW+3)
            service.on_quote(dict(QUOTE,last=97,exchange_ts_ms=NOW+1),NOW+1,3000)
            self.assertEqual(state.history('A')[-1][1],'STOP')
            report=service.report("ABC",{}, {}, {},NOW+2,3000)
            self.assertEqual(report["status"],"BEKLE")
            self.assertIn("teyit",report["reason"])
            self.assertEqual(state.db.execute('SELECT COUNT(*) FROM confirmed_exits').fetchone()[0],0)
            apply(state,sale,NOW+3)
            self.assertRaises(ValueError,apply,state,sale,NOW+3)

    def test_topics(self):
        r=self.ingest(dict(BASE,kind='EKAP',title='İhale ve sözleşme',event_id='X'))
        self.assertEqual(r['topics'],['ihale'])

    def test_ranked_universe(self):
        service=AnalysisService(self.data)
        quotes,books,trades={},{},{}
        for up in (True,False):
            for i in range(7):
                symbol=('A' if up else 'B')+str(i)
                quotes[symbol]=dict(QUOTE,symbol=symbol)
                self.ingest(dict(CTX,symbol=symbol))
                self.ingest(dict(FUND,symbol=symbol,income=10 if up else -10))
                bars=[[NOW-j*DAY,99,100,98,99,100] if up else
                      [NOW-j*DAY,101,102,100,101,100] for j in range(40,0,-1)]
                bars[-1]=[NOW-DAY,100,100 if up else 101,98 if up else 99,100,200 if up else 50]
                self.ingest(dict(BASE,kind='candles',symbol=symbol,bars=bars))
                book=dict(symbol=symbol,source='TEST',exchange_ts_ms=NOW,
                          bids=[dict(price=99.9-j*.1,quantity=80 if up else 20) for j in range(25)],
                          asks=[dict(price=100+j*.1,quantity=20 if up else 80) for j in range(25)])
                books[symbol]=book
                service.remember_book(book,dict(book,exchange_ts_ms=NOW-300))
                trades[symbol]=[dict(symbol=symbol,source='TEST',quantity=20,price=100,
                                     exchange_ts_ms=NOW,aggressor_side='BUY' if up else 'SELL',
                                     execution_id=str(j)) for j in range(5)]
        def run(now=NOW):
            return service.shortlist(quotes.keys(),quotes,books,trades,now,3000)
        self.assertEqual(run(),dict(up=[],down=[]))
        service.verify=lambda *args:True
        self.assertEqual([row['symbol'] for row in run()['up']],['A0','A1','A2','A3','A4'])
        self.assertEqual(len(run()['down']),5)
        self.assertEqual(run(NOW+3001),dict(up=[],down=[]))
        service.previous_books.clear()
        self.assertEqual(run(),dict(up=[],down=[]))

    def test_contract_not_bid(self):
        self.ingest(dict(FUND,months=12,prior_revenue=80))
        for stage in ('signed','bid','cancelled'):
            self.ingest(dict(BASE,kind='EKAP',title='İhale',event_id=stage,stage=stage,amount_try=5))
        report=self.data.report('ABC',NOW)
        self.assertEqual(report['financial']['growth_pct'],25)
        self.assertEqual([x.get('contract_to_revenue_pct') for x in report['events']],[5,None,None])

    def test_macro(self):
        event=dict(BASE,kind='ECONOMY',title='Faiz',event_id='A',actual=10,consensus=12,unit='puan')
        self.assertEqual(self.ingest(event)['surprise'],-2)
        self.assertRaises(ValueError,self.ingest,dict(event,actual=True))

    def test_quarter_and_annual(self):
        self.ingest(dict(FUND,months=3,operating_cash=-1))
        for name in ['AA','BB','CC']:
            self.ingest(dict(FUND,months=12,symbol=name))
        f=self.data.report('ABC',NOW)['financial']
        self.assertTrue(f['cash_divergence'])
        self.assertEqual(f['peer_count'],0)

    def test_fast_depth_anchor(self):
        service=AnalysisService(self.data)
        previous=None
        for i in range(10):
            book=dict(symbol='ABC',source='TEST',exchange_ts_ms=NOW+i*50,bids=[dict(quantity=20)],asks=[dict(quantity=10)])
            service.remember_book(book,previous)
            previous=book
        self.assertTrue(service.stable('ABC',book,NOW+450,3000,20))
        service.remember_book(dict(book,source='OTHER'),book)
        self.assertFalse(service.stable('ABC',book,NOW+450,3000,20))
