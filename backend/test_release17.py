import json, os, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
import feed, forinvest, observability, server
from position_monitor import monitor
from test_forinvest import financial, NOW, META
import test_gateway_http_e2e as http


class Release(unittest.TestCase):
    def test_catalog(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,BIST_UNIVERSE_FILE=d+'/u',BIST_EXPECTED_COUNT='576',BIST_DYNAMIC_CATALOG='1'):
            p=Path(d)/'u'
            for size in (576,577,575):
                doc=dict(complete=True,symbols=['S'+str(i) for i in range(size)],count=size,as_of_ms=1,expires_ms=5000)
                p.write_text(json.dumps(doc))
                self.assertEqual(len(feed.universe(1000)[0]),size)
            for bad in [dict(complete=False),dict(count=576),dict(expires_ms=100),dict(symbols=['ABC']*575)]:
                p.write_text(json.dumps(dict(doc,**bad)))
                with self.assertRaises(ValueError):
                    feed.universe(1000)

    def test_scale_and_publication(self):
        for scale in (1,1000,1000000):
            meta=dict(META['ABC'],unit=scale,published_ms=NOW-100)
            row=forinvest.financial(financial(),'ABC',NOW,dict(ABC=meta))
            self.assertEqual(row['revenue'],100*scale)
        for field in [dict(unit=0),dict(unit=True),dict(published_ms=NOW+1),dict(published_ms=1)]:
            with self.assertRaises(ValueError):
                forinvest.financial(financial(),'ABC',NOW,dict(ABC=dict(meta,**field)))

    def test_ticks(self):
        for ticks,expected in [(1,'NONE'),(2,'NEAR_STOP'),(3,'NEAR_STOP')]:
            r=monitor(12,9,11,.5,2,15,[i/2 for i in range(16,31)],fresh=True,continuous=True,warning_ticks=ticks)
            self.assertEqual(r['state'],expected)
            self.assertEqual(r['ticks_to_stop'],2)
            self.assertGreaterEqual(r['stop'],9)

    def test_metrics(self):
        self.assertGreater(observability.sample()['free_disk_bytes'],0)


class MetadataCase(unittest.TestCase):
    setUp=http.GatewayHTTPTests.setUp
    tearDown=http.GatewayHTTPTests.tearDown
    request=http.GatewayHTTPTests.request

    def test_flow_http(self):
        from test_paired_flow import sample,FIELDS
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,BIST_SYMBOLS='ABC',BIST_EXPECTED_COUNT='1',FI_EXPORT=d+'/data'),patch.multiple(server,_published={},_fi_snapshots={},_fi_previews={},_collector=forinvest.Collector()):
            from datetime import datetime,timezone
            date=datetime.now(timezone.utc).isoformat()
            now=time.time_ns()//1000000
            q,f=sample(['ABC'])
            q[0]['DateTime']=f[0]['t']=date
            snapshots=forinvest.paired(q,f,FIELDS,now)
            Path(d+'/data').write_text(json.dumps(dict(updated_ms=now,rows=[],pending=[],rejected=0,snapshots=snapshots)))
            server.load_export()
            status,result=self.request('GET','/v1/research/ABC','client-test')
            self.assertEqual(status,200)
            self.assertEqual(result['active_flow']['net'],20)
            self.assertFalse(result['provider_verified'])
            self.assertEqual(result['status'],'BEKLE')
            self.assertNotIn('ABC',server._quotes)
            self.assertNotIn('ABC',server._books)

    def test_pending36(self):
        with tempfile.TemporaryDirectory() as d,patch.dict('os.environ',BIST_SYMBOLS=','.join('S'+str(i) for i in range(576)),FI_EXPORT=d+'/raw'),patch.multiple(server,_published={},_fi_snapshots={},_fi_previews={},_collector=forinvest.Collector()):
            pending=['S'+str(i) for i in range(36)]
            sample=dict(updated_ms=time.time_ns()//1000000,rows=[],pending=pending,
                        previews={s:dict(required=['unit']) for s in pending},
                        rejected=1,rejected_financial=['S36'])
            Path(d+'/raw').write_text(json.dumps(sample))
            server.load_export()
            r=self.request('GET','/v1/status','client-test')[1]['research']
            self.assertEqual((r['financial'],r['metadata_pending'],r['financial_rejected'],r['financial_missing']),(0,36,1,539))
            self.assertEqual(r['metadata_fields']['unit'],36)
