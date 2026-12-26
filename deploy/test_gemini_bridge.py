"""Synthetic-only tests, never make a network request."""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
import os
import time
import json
import unittest

from gemini_fixtures import snapshot
import gemini_review as g
import explain
import alarms


class Inline:
    def __init__(self,target,daemon):
        self.start=target


class Bridge(unittest.TestCase):
    def setUp(self):
        self.n=time.time_ns()//1000000
        self.rows=snapshot(self.n)
        self.questions=[]
        self.client=g.Reviewer(lambda q,r: all(item.source=='TEST' for item in r))
        self.need={'net avantaj TL':{'senaryo'},'lot artışı':{'senaryo'}}
        self.published=[]
        self.enterContext(patch.dict(os.environ,BIST_GEMINI_FREE_CONFIRMED='yes',GEMINI_API_KEY='dummy'))
        self.enterContext(patch.object(g,'Thread',Inline))
        self.send=self.enterContext(patch.object(g,'request',return_value=self.reply()))

    def reply(self,relation='birlikte'):
        text=json.dumps(dict(ids=[6,7],relation=relation))
        return dict(candidates=[dict(finishReason='STOP',content=dict(parts=[dict(text=text)]))]),dict(http=200,transport=0)

    def ask(self,q='ABC net avantaj ve lot artışı?',client=None):
        return (client or self.client).submit('question',q,'ABC',lambda:self.rows,self.need,
                                      self.published.append,connected=True,opened=True)

    def test_no_export(self):
        self.assertFalse(self.ask(client=g.Reviewer()))
        self.assertFalse(self.ask('ABC satış tutarım nedir?'))
        self.rows=(replace(self.rows[0],source='PRIVATE'),)+self.rows[1:]
        self.assertFalse(self.ask())
        self.send.assert_not_called()

    def test_bad_inputs(self):
        original=self.rows
        for params in [dict(verified=False),dict(expires_ms=self.n),dict(observed_ms=self.n+50000),
                       dict(symbol='XYZ'),dict(metric='lot artışı'),dict(value=float('nan'))]:
            self.rows=(replace(original[0],**params),)+original[1:]
            self.assertFalse(self.ask())
        self.send.assert_not_called()

    def test_changed_data(self):
        def change(*args):
            self.rows=self.rows[:-1]+(replace(self.rows[-1],value=78),)
            return self.reply()
        self.send.side_effect=change
        self.assertTrue(self.ask())
        self.assertFalse(self.published)

    def test_quota(self):
        self.send.return_value=({},dict(http=429,transport=0))
        self.ask()
        self.assertFalse(self.ask('Başka soru'))
        self.assertFalse(self.published)
        self.send.assert_called_once()

    def test_deadline_and_false_relation(self):
        with patch.object(g.time,'monotonic',side_effect=[1,1,4]):
            self.ask()
        self.send.return_value=self.reply('uyum')
        self.ask('İkinci soru')
        self.assertFalse(self.published)

    def test_event_and_duplicate(self):
        after=dict(source='TEST',timestamp=self.n,expires=self.n+60000,status='İZLE',scenarios=[{}])
        def call():
            return self.client.changes({},after,'ABC',lambda:self.rows,dict(cycle=self.need),
                                       self.published.append,connected=True,opened=True)
        self.assertTrue(call())
        self.assertFalse(call())
        self.assertIn('lot artışı 4',self.published[0]['text'])
        self.assertIn('net avantaj TL',self.published[0]['text'])
        for status in ('NEAR_STOP','STOP'):
            after.update(status=status)
            self.assertFalse(call())
        self.send.assert_called_once()

    def test_depth_and_question(self):
        for k in (10,15,20,25):
            with patch.dict(os.environ,BIST_DEPTH=str(k)):
                self.rows=snapshot(self.n)
                self.assertTrue(self.ask(client=g.Reviewer(lambda q,r: True)))
        self.assertEqual(len(self.published),4)

    def test_sale_guard_at_endpoint_boundary(self):
        monitor=SimpleNamespace(rows={'ABC':dict(lot=7,cost=12)},latest={})
        for q in ('XYZ satış tutarı?', 'ABC sattım elime ne kadar geçti?'):
            result=explain.answer(q,monitor,'Senaryoda 250 TL',self.n)
            self.assertFalse(result['model'])
            self.assertNotIn('250',result['text'])
            self.assertIn('Doğrulanmış satış',result['text'])

class Market(unittest.TestCase):
    def test_boundaries(self):
        from ai_evidence import market_records
        for levels in (10,15,20,25):
            with patch.dict(os.environ,BIST_DEPTH=str(levels)):
                common=dict(source='TEST',symbol='ABC',exchange_ts_ms=100)
                quote=dict(common,bid=100,ask=101,last=100,volume=555)
                book=dict(common,bids=[dict(price=100-i,quantity=1) for i in range(levels)],
                          asks=[dict(price=101+i,quantity=1) for i in range(levels)])
                scan=dict(observed_ms=100,provider_verified=True,candidates=dict(
                    up=[dict(symbol='ABC')],down=[]))
                report=dict(common,provider_verified=True,depth_confirmed=True,evidence_ms=100,
                    expires_ms=200, AKD=dict(source='TEST',entries=[['K',2]],available_ms=100),
                    AKDE=dict(source='TEST',entries=[['BofA',-2]],available_ms=100),
                    candles=dict(source='TEST',available_ms=100,as_of=100,trend=1),
                    broker_behavior=dict(source='TEST',ts=100,expires=150,leaders=[
                        dict(code='BofA',net=-2)],tested=5,hits=3))
                def read(t=110,verify=lambda r:True):
                    return market_records('ABC',t,100,quote,book,report,scan,verify)
                self.assertEqual(len(read()),10)
                self.assertFalse(read(200))
                self.assertFalse(read(verify=lambda r:False))
                scan['candidates']['down'].append(dict(symbol='ABC'))
                self.assertFalse(read())
                scan['candidates']['down'].clear()
                book['asks'].pop()
                self.assertFalse(read())

class TimeoutIsolation(unittest.TestCase):
    def test_pending_review_and_timeout(self):
        from threading import Event, Thread
        from trailing import trailing_stop
        from types import SimpleNamespace
        pending,release,done=Event(),Event(),Event()
        rows=snapshot(time.time_ns()//1000000)
        client=g.Reviewer(lambda q,r:r==rows)
        published=[]
        def timeout(*args):
            pending.set()
            release.wait(2)
            return {},dict(http=0,transport=28)
        def worker(target,daemon):
            def run():
                try:target()
                finally:done.set()
            return Thread(target=run,daemon=daemon)
        with patch.dict(os.environ,BIST_GEMINI_FREE_CONFIRMED='yes',GEMINI_API_KEY='dummy',BIST_LOCAL_OLLAMA=''), \
             patch.object(g,'request',side_effect=timeout),patch.object(g,'Thread',worker):
            self.assertTrue(client.submit('question','ABC lot artışı?', 'ABC',lambda:rows,
                            {'lot artışı':{'senaryo'}},published.append,connected=True,opened=True))
            try:
                self.assertTrue(pending.wait(1))
                stop=trailing_stop(9.96,10.07,.05,2,12,[9.96,9.97,9.98],fresh=True,continuous=True)
                self.assertEqual(str(stop),'9.97')
                for price,expected in [(10,'NEAR_STOP'),(9.93,'STOP')]:
                    self.assertEqual(alarms.evaluate(price,stop,12,[9.99,9.98,9.97],9.96,
                                     fresh=True,continuous=True),expected)
            finally:release.set()
            self.assertTrue(done.wait(1))
            self.assertFalse(published)
            reply=explain.answer('ABC',SimpleNamespace(rows={},latest={}), '',time.time_ns()//1000000)
            self.assertFalse(reply['model'])
            self.assertIn('Kural özeti',reply['text'])
