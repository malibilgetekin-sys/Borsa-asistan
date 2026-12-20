"""Exercise actual HTTP serialization and Java presentation; fixtures stay in this process."""
import json
import subprocess
import sys
import time
from unittest.mock import patch
import server
from test_gateway_http_e2e import GatewayHTTPTests
from research import DAY


def run():
    case=GatewayHTTPTests()
    case.setUp()
    try:
        def post(kind,data):
            status,_=case.request('POST','/internal/v1/'+kind,'ingest-test',data)
            assert status==202,status
        now=int(time.time()*1000)
        base=dict(symbol='ABC',source='UNIT',available_ms=now)
        post('research',dict(base,kind='KAP',event_id='test',title='Test'))
        post('research',dict(base,kind='financial',period_ms=now-DAY,currency='TRY',sector='Test',
                             income=1,revenue=10,cash=2,debt=3,equity=1,operating_cash=5,capex=2))
        bars=[[now-i*DAY,11,12,10,11,100] for i in range(40,0,-1)]
        post('research',dict(base,kind='candles',bars=bars))
        post('research',dict(base,kind='custody',days=[[now-DAY,[['X',1]]],[now,[['X',2]]]]))
        flow=dict(symbol='ABC',source='UNIT',status='LIVE',exchange_ts_ms=now)
        post('quote',dict(flow,bid=99,ask=100,last=100,volume=15))
        post('akde',dict(flow,entries=[['X',2,1]]))
        post('order-book',dict(symbol='ABC',source='UNIT',status='LIVE',exchange_ts_ms=now,
             bids=[dict(price=99-i,quantity=1) for i in range(25)],
             asks=[dict(price=100+i,quantity=2) for i in range(25)]))
        server.record_scan()
        lines=[]
        for path in ('scan/experimental','scan/history','research/ABC','market/ABC','opportunities','status'):
            status,result=case.request('GET','/v1/'+path,'client-test')
            assert status==200
            lines.append(json.dumps(result))
        subprocess.run(['java','-ea','-cp',sys.argv[1],'ReportTest','http'],input='\n'.join(lines),text=True,check=True)
    finally:
        case.tearDown()


if __name__=='__main__':
    with patch.dict('os.environ',BIST_SYMBOLS='ABC'):
        run()
