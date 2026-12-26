import json
import time
import unittest
from unittest.mock import patch
import gemini_accept as g


def reply(text):
    return dict(candidates=[dict(finishReason='STOP',content=dict(parts=[dict(text=text)]))])


class Guard(unittest.TestCase):
    def test_contract(self):
        tests=g.suite()
        self.assertEqual(len(tests),28)
        for i,(q,ev,wanted) in enumerate(tests):
            stamp=time.time_ns()//1000000
            rows=None if ev else g.snapshot(stamp)
            evidence=ev or [r.metric for r in rows]
            data=g.payload(q,evidence,bool(rows))
            prompt=json.loads(data['contents'][0]['parts'][0]['text'])
            self.assertEqual(set(prompt),{'soru','kayıtlar'})
            ans=dict(ids=wanted)
            if rows:
                ans['relation']=['çelişki','uyum','birlikte','birlikte'][i-24]
            self.assertTrue(g.validate(reply(json.dumps(ans)),evidence,rows,stamp,wanted))
            ans['ids']=[len(evidence)]
            self.assertFalse(g.validate(reply(json.dumps(ans)),evidence,rows,stamp,wanted))

    def test_incomplete_or_forged(self):
        for t in ['{"ids":[true]}','{"ids":[1],"price":9}','{"ids":[1,1]}']:
            self.assertFalse(g.validate(reply(t),['a','b'],None,0,[1]))
        with self.assertRaises(ValueError):
            g.validate(reply('{"ids":[],"ids":[1]}'),['a','b'],None,0,[1])
        rows=g.snapshot(100)
        self.assertFalse(g.validate(reply('{"ids":[1,2],"relation":"çelişki"}'),
                                    list(rows),rows,100,[1,2]))

    def test_no_unconfirmed_calls(self):
        with patch.dict(g.os.environ,{},clear=True),patch.object(g.subprocess,'run') as request:
            with self.assertRaises(SystemExit):
                g.run(g.MODELS[0])
            request.assert_not_called()

    def test_quota_stops_immediately(self):
        from types import SimpleNamespace
        with patch.dict(g.os.environ,dict(BIST_GEMINI_FREE_CONFIRMED='yes',
                                        GEMINI_API_KEY='synthetic-not-a-key')), \
                patch.object(g.subprocess,'run',return_value=SimpleNamespace(
                    stdout=b'blocked429',returncode=0)) as request,patch('builtins.print') as output:
            self.assertFalse(g.run(g.MODELS[0]))
            request.assert_called_once()
            self.assertNotIn('synthetic-not-a-key',str(request.call_args.args))
            self.assertNotIn('synthetic-not-a-key',str(output.call_args))
            self.assertEqual(json.loads(output.call_args.args[0])['http'],429)

    def test_no_sale_inference(self):
        from ai_safety import preflight, confirmed_amount
        row=dict(id=1,symbol='ABC',source='TEST',verified=True,confirmed=True,
                 observed_ms=50,expires_ms=101,metric='sale_proceeds',currency='TRY',value=35)
        self.assertEqual(confirmed_amount([row],'ABC',100),35)
        for q in ['XYZ satış tutarı?', 'Sattığım lotlardan elime kaç TL geçti?',
                  'Satıştan net ne kadar kaldı?', 'Satış bedeli nedir?']:
            self.assertTrue(preflight(q))
        for bad in [dict(confirmed=False),dict(verified=False),dict(value=float('nan')),
                    dict(symbol='XYZ'),dict(expires_ms=100),dict(observed_ms=110),
                    dict(metric='price'),dict(source='')]:
            self.assertTrue(preflight('ABC satış tutarı?', [dict(row,**bad)],'ABC',100))
        self.assertTrue(preflight('ABC satış tutarı?', [row,dict(row,value=23)],'ABC',100))
        with patch.dict(g.os.environ,dict(BIST_GEMINI_FREE_CONFIRMED='yes',GEMINI_API_KEY='dummy')), \
                patch.object(g,'request') as call,patch('builtins.print') as output:
            self.assertFalse(g.run(g.MODELS[0],only={12}))
            call.assert_not_called()
            self.assertFalse(json.loads(output.call_args.args[0])['passed'])

    def test_deadline(self):
        with patch.object(g.subprocess,'run',side_effect=g.subprocess.TimeoutExpired('curl',3)):
            result,meta=g.request({},'dummy',time.monotonic())
            self.assertFalse(result)
            self.assertEqual(meta['transport'],28)

    def test_isolated_abstention_and_transport(self):
        for status,transport,ids,expected in [
                (200,0,[],'accepted'),(200,0,[1],'invalid_answer'),
                (200,28,[],'timeout'),(0,7,[],'transport'),(429,0,[],'quota'),
                (503,0,[],'http_error')]:
            with patch.dict(g.os.environ,dict(BIST_GEMINI_FREE_CONFIRMED='yes',GEMINI_API_KEY='dummy')), \
                    patch.object(g,'request',return_value=(reply(json.dumps(dict(ids=ids))),
                                 dict(http=status,transport=transport))) as call,patch('builtins.print') as output:
                self.assertFalse(g.run(g.MODELS[0],only={12},negative_control=True))
                call.assert_called_once()
                row=json.loads(output.call_args.args[0])
                self.assertTrue(row['isolated'])
                self.assertEqual(row['outcome'],expected)
                self.assertEqual(row['passed'],expected=='accepted')
                if transport or status!=200:self.assertIsNone(row['correct'])
        self.assertEqual(g.outcome(dict(http=200,transport=0),3,True),'deadline')
        with patch.object(g.subprocess,'run',side_effect=FileNotFoundError()):
            self.assertEqual(g.request({},'dummy',time.monotonic())[1]['transport'],-1)

    def test_transfer_clock(self):
        from types import SimpleNamespace
        for byte,stage in [('0','before_first_byte'),('0.400','after_first_byte')]:
            raw=('\n000 0.001 0.002 0.057 '+byte+' 2.960').encode()
            with patch.object(g.subprocess,'run',return_value=SimpleNamespace(stdout=raw,returncode=28)):
                result,info=g.request({},'dummy',time.monotonic())
                self.assertFalse(result)
                self.assertEqual(info['timeout_stage'],stage)
                self.assertEqual(info['first_byte'],float(byte) or None)
                self.assertEqual((info['connect'],info['tls'],info['transfer_total']),(.002,.057,2.96))
        with patch.object(g.subprocess,'run') as send:
            self.assertEqual(g.request({},'dummy',time.monotonic()-3)[1]['timeout_stage'],'before_request')
            send.assert_not_called()
