import unittest,os,hashlib,time,json,tempfile
from pathlib import Path
from unittest.mock import patch
import catalog,cost_cycle


def fixture(test):
    now=time.time_ns()//1000000
    temp=tempfile.TemporaryDirectory()
    test.addCleanup(temp.cleanup)
    p=Path(temp.name)/'fixture.json'
    shares=[dict(code=code,isin='TR00000000%02d'%i,name='Synthetic '+code,state='HALTED' if code=='HALT' else 'ACTIVE') for i,code in enumerate(('ABC','XYZ','THYAO','ASELS','HALT','AAA','BBB'))]
    p.write_text(json.dumps(dict(source='https://www.borsaistanbul.com/synthetic-test-only',as_of_ms=now-5000,expires_ms=now+3600000,complete=True,count=len(shares),shares=shares)))
    env=patch.dict(os.environ,BIST_SHARE_CATALOG=str(p),BIST_SHARE_SHA256=hashlib.sha256(p.read_bytes()).hexdigest())
    env.start()
    test.addCleanup(env.stop)
    return p


class Catalog(unittest.TestCase):
    def test_membership(self):
        p=fixture(self)
        self.assertEqual(catalog.active('THYAO')['name'],'Synthetic THYAO')
        for code in ['HALT','12345','ABCD','ZZZZZ','THYOL','SARA']:
            with self.assertRaises(ValueError):catalog.active(code)
        p.write_text('{}')
        with self.assertRaises(ValueError):catalog.active('THYAO')
    def test_no_master(self):
        with patch.dict(os.environ,{'BIST_SHARE_CATALOG':'/missing'}):
            with self.assertRaises(ValueError):catalog.active('THYAO')
    def test_ingress(self):
        from test_gateway_http_e2e import GatewayHTTPTests
        h=GatewayHTTPTests()
        h.setUp()
        self.addCleanup(h.doCleanups)
        self.addCleanup(h.tearDown)
        for code in ('ABCD','ZZZZZ','12345','HALT'):
            self.assertEqual(h.request('POST','/internal/v1/quote','ingest-test',dict(h.quote(),symbol=code))[0],422)
        self.assertEqual(h.request('GET','/v1/catalog','client-test')[0],200)
        with patch.dict(os.environ,BIST_SHARE_CATALOG='/missing'):
            self.assertEqual(h.request('GET','/v1/catalog','client-test')[0],503)

    def test_value_alert_history(self):
        import continuity
        fixture(self)
        with tempfile.TemporaryDirectory() as d:
            m=cost_cycle.Monitor()
            s=continuity.Store(d,'x'*48,m)
            n=time.time_ns()//1000000
            rows=cost_cycle.portfolio(dict(cash=50,cashKnown=True,buy=.0009,sell=.0009,rows=[dict(code='abc',cost=8,lot=10,charges=1)]))
            s.replace(rows,3,n)
            s.configure_alert(dict(symbol='ABC',level=10,direction='above'))
            s.db.close()
            m=cost_cycle.Monitor()
            s=continuity.Store(d,'x'*48,m)
            s.archive_value(n)
            self.assertFalse(s.nav)
            m.latest['ABC']=dict(timestamp=n,expires=n+3000,status='İZLE',price=10,source='SYNTHETIC',risk=dict(stop=9))
            s.remember('ABC',n)
            s.archive_value(n)
            self.assertEqual(s.nav[-1]['nav'],150)
            s.evaluate_alert('ABC',n)
            key,_=s.take(n+1)
            s.ack(key,True,n+2)
            s.evaluate_alert('ABC',n+3)
            self.assertIsNone(s.take(n+4))
            for i in range(1,1030):
                m.latest['ABC'].update(timestamp=n+i,price=11,risk=dict(stop=i))
                s.remember('ABC',n+i)
            s.save()
            s.db.close()
            s=continuity.Store(d,'x'*48,cost_cycle.Monitor())
            self.assertEqual(s.nav[-1]['nav'],150)
            self.assertTrue(s.thresholds['ABC']['sent'])
            self.assertEqual(len(s.memory['ABC']),1024)
            self.assertEqual(s.db.execute('select count(*) from decisions').fetchone()[0],6)
            s.db.close()

    def test_multiples_and_comparisons(self):
        from research import Research
        from feed import compare_stream
        now=time.time_ns()//1000000
        r=Research()
        r.ingest(dict(symbol='ABC',kind='financial',period_ms=now-1000,available_ms=now,months=12,
            sector_type='industry',source='TEST',sector='Test',currency='TRY',revenue=100,income=5,
            debt=10,equity=50,cash=5,operating_cash=20,capex=6,inflation_adjusted=False,
            valuation_ms=now,market_value=100,ebitda=10),now)
        f=r.report('ABC',now)['financial']
        self.assertEqual((f['price_book'],f['price_earnings'],f['ev_ebitda']),(2,20,10.5))
        for kind,fields in [('trade',dict(quantity=1,price=10,aggressor_side='BUY',execution_id='11')),
                            ('akde',dict(entries=[['A',1,2]])),('order-book',dict(bids=[1]*25,asks=[2]*25))]:
            primary=dict(fields,symbol='ABC',source='ONE',exchange_ts_ms=now,status='LIVE')
            primary['reference']=dict(primary,source='TWO')
            self.assertTrue(compare_stream(kind,primary,'TWO',now,500))
            primary['reference'][next(iter(fields))]=None
            self.assertFalse(compare_stream(kind,primary,'TWO',now,500))
