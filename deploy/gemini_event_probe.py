"""One opt-in synthetic event through the bounded worker. No real data inputs."""
import json
import time
from threading import Event
from unittest.mock import patch
from gemini_fixtures import snapshot
from alarms import evaluate
import gemini_review as g


def run():
    n=time.time_ns()//1000000
    rows=snapshot(n)
    event=dict(source='TEST',timestamp=n,expires=n+60000,status='İZLE',scenarios=[{}])
    expected={'cycle':{'net avantaj TL':{'senaryo'},'lot artışı':{'senaryo'}}}
    client=g.Reviewer(lambda q,r: r==rows and all(row.source=='TEST' for row in r))
    done=Event()
    responses=[]
    timings=[]
    send=g.request

    def measured(*args):
        result,stats=send(*args)
        timings.append(stats)
        return result,stats

    def receive(reply):
        responses.append(reply)
        done.set()

    def submit():
        return client.changes({},event,'ABC',lambda:rows,expected,receive,
                              connected=True,opened=True)

    start=time.monotonic()
    with patch.object(g,'request',measured):
        if not submit():
            raise SystemExit('Test çağrısı kapalı')
        duplicate=submit()
        alarms=[evaluate(p,9.97,12,(9.99,9.98,9.97),9,fresh=True,continuous=True)
                for p in (10,8)]
        delivered=done.wait(max(0,3-(time.monotonic()-start)))
        elapsed=time.monotonic()-start
    passed=(not duplicate and len(timings)==1 and delivered and elapsed<3
            and alarms==['NEAR_STOP','STOP'] and len(responses)==1
            and all(metric in responses[0]['text'] for metric in expected['cycle']))
    print(json.dumps(dict(seconds=elapsed,alarms=alarms,duplicate=duplicate,
                          published=delivered,passed=passed,requests=timings)))
    return passed


if __name__=='__main__':
    raise SystemExit(0 if run() else 1)
