"""Optional local Ollama. The model may select evidence, never supply figures or commands."""
import http.client
import json
import os
import re
import threading
import time

slot=threading.BoundedSemaphore(1)
_last_success=None

def recently_verified():
    last=_last_success
    return bool(last and time.monotonic()-last[0]<60 and
                last[1:]==(os.getenv('BIST_LOCAL_OLLAMA'),os.getenv('BIST_MODEL_SHA256')))



def answer(question,monitor,summary,now):
    if not isinstance(question,str) or not 1<=len(question.strip())<=320:raise ValueError()
    facts=[]
    if summary:facts.append((summary,None))
    if monitor.rows:
        cash=next(iter(monitor.rows.values())).get("cash")
        if cash is not None:facts.append((f"Kayıtlı nakit {cash:.2f} TL",None))
    for code,p in monitor.rows.items():
        live=monitor.latest.get(code,{})
        facts.append((f"{code} · {p['lot']} lot · kayıtlı birim maliyet {p['cost']} TL",None))
        if live.get('expires',0)>now and live.get('timestamp',now+1)<=now:
            risk=live.get('risk',{})
            for plan in live.get("scenarios",[])[:2]:
                facts.append((f"{code} · Koşullu senaryo {plan.get('sell_lots')} lot satış ve {plan.get('buy_lots')} lot geri alım. Net avantaj {plan.get('advantage')} TL. Gerçekleşmiş işlem değildir.",live["expires"]))
            facts.append((f"{code} · {live['status']} · {live['reason']} Stop {risk.get('stop','–')} · hedef {risk.get('target','–')}",live['expires']))
        else:
            facts.append((code+' · Yeni doğrulanmış veri bekleniyor.',None))
    facts.sort(key=lambda f:f[0].split(' ')[0] not in question.upper())
    facts=facts[:32]
    model=os.getenv('BIST_LOCAL_OLLAMA','')
    if re.search(r"qwen3.*0[._-]?6b",model,re.I):model=""
    def current(entries):
        stamp=time.time()*1000
        return [text for text,expires in entries if expires is None or expires>stamp]
    def rules():
        return dict(model=False,text='Kural özeti · üretken model yanıtı yok\n'+'\n'.join(current(facts)[:6]))
    if not facts or not re.fullmatch('[a-zA-Z0-9._:-]{1,80}',model) or 'cloud' in model.lower() or not slot.acquire(False):
        return rules()
    global _last_success
    _last_success=None
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=3)
    try:
        pin=os.getenv('BIST_MODEL_SHA256','')
        if not re.fullmatch('[a-f0-9]{64}',pin):return rules()
        conn.request('GET','/api/tags')
        tags=conn.getresponse()
        if tags.status!=200 or not any(m.get('name')==model and m.get('digest')==pin for m in json.loads(tags.read(1048576))['models']):
            return rules()
        payload=dict(model=model,stream=False,think=False,format='json',options=dict(temperature=0,num_predict=64),
                     prompt='Soruyla ilgili en fazla 5 kanıtın sıfırdan başlayan indislerini {"ids":[0]} şeklinde seç. '+
                     json.dumps(dict(question=question,evidence=[x[0] for x in facts]),ensure_ascii=False))
        conn.request('POST','/api/generate',json.dumps(payload),{'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:return rules()
        output=json.loads(response.read(32768))
        if output.get('done') is not True or output.get('model')!=model:return rules()
        ids=json.loads(output['response'])['ids']
        if not isinstance(ids,list) or not 1<=len(ids)<=5 or not all(type(i)==int and 0<=i<len(facts) for i in ids):
            return rules()
        valid=[facts[i][0] for i in dict.fromkeys(ids) if facts[i][1] is None or facts[i][1]>time.time()*1000]
        if valid:_last_success=(time.monotonic(),model,pin)
        return dict(model=True,text='Modelin seçtiği kayıtlar\n'+'\n'.join(valid)) if valid else rules()
    except Exception:
        return rules()
    finally:
        conn.close()
        slot.release()
