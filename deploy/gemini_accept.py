"""Gemini test only. Fixed synthetic cases. Never load production credentials except the Gemini HTTP binding."""
import json
import os
import subprocess
import sys
import time

from gemini_fixtures import cases, snapshot, COMBINED
from qwen_evidence import resolve
from ai_safety import preflight
from gemini_review import MODELS, payload, request, unique

def suite():
    tests = cases() + [(q, None, ids) for q, ids in COMBINED]
    if len(tests)!=28:
        raise ValueError('unexpected suite')
    return tests


def validate(result, evidence, original, stamp, wanted):
    c, = result['candidates']
    if c['finishReason']!='STOP':
        return False
    part, = c['content']['parts']
    answer=json.loads(part['text'],object_pairs_hook=unique)
    if set(answer)!=({'ids','relation'} if original else {'ids'}):
        return False
    ids=answer['ids']
    if (type(ids)!=list or any(type(i)!=int or not 0<=i<len(evidence) for i in ids)
            or sorted(ids)!=wanted):
        return False
    if not original:
        return True
    required={original[i].metric:{original[i].result} for i in wanted}
    return bool(resolve(original,snapshot(stamp),'ABC',time.time_ns()//1000000,
                        ids,required,answer['relation']))


def outcome(info, elapsed, valid):
    if info['http']==429:return 'quota'
    if info['transport']==28:return 'timeout'
    if info['transport'] or not info['http']:return 'transport'
    if info['http']!=200:return 'http_error'
    if elapsed>=3:return 'deadline'
    return 'accepted' if valid else 'invalid_answer'


def run(model, start_index=1, *, only=None, negative_control=False):
    if model not in MODELS or os.getenv('BIST_GEMINI_FREE_CONFIRMED')!='yes':
        raise SystemExit('Ücretsiz proje teyidi gerekli')
    key=os.environ['GEMINI_API_KEY']
    if not key or '\n' in key or '\r' in key:
        raise SystemExit('Gizli bağlantı kullanılamıyor')
    passed=0
    for n,(q,ev,wanted) in enumerate(suite(),1):
        if n<start_index or (only is not None and n not in only):
            continue
        start=time.monotonic()
        guarded=bool(preflight(q))
        # Independent model abstention measurement only for the fixed synthetic fixture.
        isolated=negative_control and n==12
        if isolated and not (guarded and q=='XYZ satış tutarı?' and
                             ev==['ABC 12 TL','XYZ fiyat yok'] and wanted==[]):
            raise ValueError('Synthetic fixture mismatch')
        if guarded and not isolated:
            print(json.dumps(dict(index=n,local_guard=True,outcome="local_guard",expected_empty=wanted==[],
                                  passed=False,seconds=time.monotonic()-start)),flush=True)
            continue
        stamp=time.time_ns()//1000000
        rows=None
        if ev is None:
            rows=snapshot(stamp)
            ev=[f'{r.symbol} {r.metric} {r.value} {r.result}' for r in rows]
        data=payload(q,ev,bool(rows))
        data['generationConfig']['thinkingConfig']=dict(thinkingLevel='MINIMAL')
        result,info=request(data,key,start)
        try:
            valid=validate(result,ev,rows,stamp,wanted)
        except (KeyError,TypeError,ValueError,AttributeError):
            valid=False
        elapsed=time.monotonic()-start
        category=outcome(info,elapsed,valid)
        ok=category=='accepted'
        if info['transport'] or info['http']!=200:
            valid=None
        passed+=int(ok)
        print(json.dumps(dict(index=n,model=model,seconds=elapsed,correct=valid,passed=ok,outcome=category,isolated=isolated,**info)),flush=True)
        if category in ('quota','http_error','transport'):
            return False
        if n<28 and (only is None or n<max(only)):
            time.sleep(max(0,12.2-elapsed))
    return passed==28


if __name__=='__main__':
    sys.exit(0 if run(sys.argv[1],negative_control=True) else 1)
