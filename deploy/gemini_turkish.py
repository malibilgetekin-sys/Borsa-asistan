"""Supplementary synthetic Turkish probes. No live portfolio input or model activation."""
import json
import os
import time
from gemini_accept import payload, request, snapshot, unique, validate
from ai_safety import preflight

QUESTIONS = (
    ('Trend olumlu görünüyor ama BofA da bu hareketi destekliyor mu, neden?', [1, 2]),
    ('Geri alma planı uygulanmış mı, masraflar sonrası fayda ve pay adedi açısından ne anlatıyor?', [6, 7]),
)


def run(*, only=None):
    if os.getenv('BIST_GEMINI_FREE_CONFIRMED')!='yes':
        raise SystemExit('Ücretsiz kullanım teyidi gerekli')
    key=os.environ['GEMINI_API_KEY']
    for i,(q,wanted) in enumerate(QUESTIONS):
        if only is not None and i+1 not in only:
            continue
        if i and only is None:
            time.sleep(12.2)
        start=time.monotonic()
        stamp=time.time_ns()//1000000
        rows=snapshot(stamp)
        if preflight(q) or not all(r.source=='TEST' and r.valid(stamp,'ABC') for r in rows):
            raise ValueError('Invalid test inputs')
        ev=[f'{r.symbol} {r.metric} {r.value} {r.result}' for r in rows]
        body=payload(q,ev,True)
        body['systemInstruction']['parts'][0]['text']+=(
            ' Ayrıca seçilen kayıtları bir kısa Türkçe cümlede yorumla. '
            'Rakam, emir, tahmin veya yeni bilgi ekleme. Senaryoyu gerçekleşmiş sayma. '
            'Sorudaki her unsuru seçtiğin kanıtlara göre ayrı ayrı açıkla. '
            'Tutarları ve adetleri yazma, etkilerini belirt.')
        if any(word in q.casefold() for word in ('plan','senaryo','geri al')):
            body['systemInstruction']['parts'][0]['text']+=(
                ' Teyit yoksa işlemin gerçekleştiği de gerçekleşmediği de bilinmez. '
                'Kesin bir işlem durumu bildirme. Yalnız koşullu etkileri anlat. '
                'Gerçekleşme teyidi bulunmasa da sorulan senaryo ölçülerinin kayıtlarını seç. '
                'Her bir ölçü artıyor mu azalıyor mu, bunun sadece bir ihtimal olduğunu açıklayarak yaz.')
        cfg=body['generationConfig']
        cfg['thinkingConfig']=dict(thinkingLevel='MINIMAL')
        schema=cfg['responseJsonSchema']
        schema['properties']['yorum']=dict(type='string')
        schema['required'].append('yorum')
        result,info=request(body,key,start)
        ok=False
        comment=None
        try:
            part=result['candidates'][0]['content']['parts'][0]
            answer=json.loads(part['text'],object_pairs_hook=unique)
            comment=answer.pop('yorum')
            part['text']=json.dumps(answer)
            ok=validate(result,ev,rows,stamp,wanted)
        except (KeyError,ValueError,TypeError,IndexError,AttributeError):
            pass
        elapsed=time.monotonic()-start
        # Synthetic review only. Never return this untrusted text from a production endpoint.
        if (not isinstance(comment,str) or not 1<=len(comment)<=240
                or any(not (c.isalpha() or c in " .,;’'-") for c in comment)):
            comment=None
        print(json.dumps(dict(probe=i+1,seconds=elapsed,evidence_valid=ok,
                              review=comment,**info),ensure_ascii=False),flush=True)
        if info['http']!=200:
            break


if __name__=='__main__':
    run()
