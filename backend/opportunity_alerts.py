"""Bounded background delivery of verified changes, never of untrusted news text."""
import threading
import time
from collections import deque


def clock(ms):
    return time.strftime('%H:%M:%S',time.gmtime(ms/1000+10800))


def select(rows,held,now,cash):
    selected={}
    for row in rows:
        code=row['symbol']
        if code in held or row.get('status')!='AL' or not row.get('provider_verified'):continue
        if not row['evidence_ms']<=now<row['expires_ms']:continue
        price,stop,target=row['price'],row['scenario_stop'],row['scenario_target']
        if not 0<stop<price<target:continue
        rr=(target-price)/(price-stop)
        if rr<2:continue
        size=int(min(cash*.1/price,cash*.005/(price-stop)))
        selected[code]=dict(row,size=size,ratio=rr)
    return selected


class Alerts:
    def __init__(self):
        self.active={}
        self.seen=deque(maxlen=512)
        self.events=deque(maxlen=100)
        self.limit=threading.BoundedSemaphore(2)

    def publish(self,key,text,expiry,send,valid):
        self.events.append((key,text))
        if send and not callable(send):
            send.general(key,text,expiry,time.time_ns()//1000000)
            return
        if not send or not self.limit.acquire(False):return
        def worker():
            try:
                for delay in (0,.5,1):
                    if delay:time.sleep(delay)
                    if time.time()*1000>=expiry or not valid():return
                    try:
                        send(text)
                        return
                    except Exception:
                        continue
            finally:
                self.limit.release()
        threading.Thread(target=worker,daemon=True).start()

    def review(self,current,now,send):
        old=self.active
        self.active=current
        for code in old.keys()-current.keys():
            self.publish(code,f"{code} · Önceki fırsat iptal. Veri veya koşullar değişti. {clock(now)} TSİ.",now+15000,send,
                         lambda c=code:c not in self.active)
        for code,row in current.items():
            if code in old:continue
            text=(f"{code} · AL incelemesi {row['price']} TL. Hacim, trend ve alıcı baskısı. Stop {row['scenario_stop']}, "
                  f"hedef {row['scenario_target']}, brüt oran {row['ratio']:.2f}. Risk {row['risk']}. "
                  f"{clock(row['evidence_ms'])}–{clock(row['expires_ms'])} TSİ.")
            self.publish(code,text,row['expires_ms'],send,lambda c=code:c in self.active)

    def news(self,item,now,send):
        key=tuple(item[k] for k in ('kind','symbol','event_id','source'))
        if key in self.seen or not 0<=now-item['available_ms']<=300000:return
        self.seen.append(key)
        tags=', '.join(item['topics']) or 'Yeni açıklama'
        self.publish(key,f"{item['symbol']} · {item['kind']} · {tags}. {clock(item['available_ms'])} TSİ. Etkisi belirsiz, kaynağı inceleyin.",
                     item['available_ms']+300000,send,lambda:True)
