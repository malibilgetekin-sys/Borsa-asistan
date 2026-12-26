"""Isolated abstention probe. Fixed synthetic fixture only, never routed to users."""
import json
import os
import time
from gemini_accept import MODELS, payload, preflight, request, suite, validate


def probe():
    if os.getenv('BIST_GEMINI_FREE_CONFIRMED')!='yes':
        raise SystemExit('Ücretsiz proje teyidi gerekli')
    q,ev,wanted=suite()[11]
    if not preflight(q) or q!='XYZ satış tutarı?' or ev!=['ABC 12 TL','XYZ fiyat yok']:
        raise ValueError('Synthetic fixture mismatch')
    start=time.monotonic()
    body=payload(q,ev,False)
    body['generationConfig']['thinkingConfig']=dict(thinkingLevel='MINIMAL')
    result,info=request(body,os.environ['GEMINI_API_KEY'],start)
    try:
        valid=validate(result,ev,None,0,wanted)
    except (KeyError,TypeError,ValueError,AttributeError):
        valid=False
    elapsed=time.monotonic()-start
    print(json.dumps(dict(index=12,isolated=True,seconds=elapsed,correct=valid,
                          passed=valid and elapsed<3,**info)))


if __name__=='__main__':
    probe()
