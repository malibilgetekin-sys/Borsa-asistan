"""Synthetic MCP catalog and projected fields, never provider documentation."""
import unittest,json,os
from unittest.mock import Mock,patch
import forinvest as fi
from test_forinvest import NOW
from analysis_service import AnalysisService
from research import Research

DATE='2026-12-20T20:00:00+03:00'
NAMES=('marketData','supplyDemandLastMinutes')
FIELDS=dict(symbol='s',timestamp='t',buy='b',sell='v',unit='LOT',minutes=5)
PROFILE={name:dict(symbol_argument='sample',arguments={}) for name in NAMES}
PROFILE['fields']=FIELDS
def sample(codes):
    return ([dict(Code=c,DateTime=DATE,Last=12,TotalVolume=5000) for c in codes],
            [dict(s=c,t=DATE,b=60,v=40) for c in reversed(codes)])

class Paired(unittest.TestCase):
    def setUp(self):
        self.client=Mock()
        self.client.inventory.return_value={name:dict(sample=dict(type='array',maxItems=2)) for name in NAMES}

    def test_pair(self):
        codes=['EFOR','KTLEV']
        self.client.read.side_effect=sample(codes)
        with patch('time.time_ns',return_value=(NOW+500)*1000000):
            snaps,stats=fi.measure(self.client,codes,PROFILE)
        self.assertEqual((stats['matched'],stats['oldest_flow_ms']),(2,500))
        engine=AnalysisService(Research())
        for code in codes:
            report=engine.report(code,{},{},{},NOW+500,3000,snaps[code])
            self.assertEqual(report['active_flow']['imbalance_pct'],20)
            self.assertEqual(report['status'],'BEKLE')
            self.assertFalse(report['provider_verified'])
            self.assertFalse(report['depth_confirmed'])
            self.assertFalse(report['active_flow']['signal_allowed'])

    def test_limit_before_call(self):
        with self.assertRaises(ValueError):fi.measure(self.client,['AAA','BBB','CCC'],PROFILE)
        self.client.read.assert_not_called()

    def test_disjoint_duplicate_skew_and_negative(self):
        q,f=sample(['EFOR'])
        for changed in [dict(f[0],s='KTLEV'),dict(f[0],t='2026-12-20T19:59:55+03:00')]:
            self.assertNotIn('active',fi.paired(q,[changed],FIELDS,NOW)['EFOR'])
        for rows in [f+f,[dict(f[0],b=-1)],[dict(f[0],v=True)]]:
            with self.assertRaises(ValueError):fi.paired(q,rows,FIELDS,NOW)
