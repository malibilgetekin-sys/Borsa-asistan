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
