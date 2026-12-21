"""Optional local Ollama. The model may select evidence, never supply figures or commands."""
import http.client
import json
import os
import re
import threading
import time

slot=threading.BoundedSemaphore(1)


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
    if re.search(r"qwen3.*0[.]6b",model,re.I):model=""
    fallback=dict(model=False,text='Yerel model kullanılamıyor. Kural özeti\n'+'\n'.join(x[0] for x in facts[:6] if x[1] is None))
    if not facts or not re.fullmatch('[a-zA-Z0-9._:-]{1,80}',model) or 'cloud' in model.lower() or not slot.acquire(False):
        return fallback
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=3)
    try:
        payload=dict(model=model,stream=False,format='json',options=dict(temperature=0,num_predict=64),
                     prompt='Soruyla ilgili en fazla 5 kanıtın sıfırdan başlayan indislerini {"ids":[0]} şeklinde seç. '+
                     json.dumps(dict(question=question,evidence=[x[0] for x in facts]),ensure_ascii=False))
        conn.request('POST','/api/generate',json.dumps(payload),{'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:return fallback
        ids=json.loads(json.loads(response.read(32768))['response'])['ids']
        if not isinstance(ids,list) or not 1<=len(ids)<=5 or not all(type(i)==int and 0<=i<len(facts) for i in ids):
            return fallback
        valid=[facts[i][0] for i in dict.fromkeys(ids) if facts[i][1] is None or facts[i][1]>time.time()*1000]
        return dict(model=True,text='Modelin seçtiği kayıtlar\n'+'\n'.join(valid)) if valid else fallback
    except Exception:
        return fallback
    finally:
        conn.close()
        slot.release()
