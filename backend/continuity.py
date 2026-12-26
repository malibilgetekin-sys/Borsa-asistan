"""Single-owner encrypted checkpoints. Caller serializes changes under gateway lock."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import stat
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import cost_cycle

AAD=b'bist-watch-v1'


class Store:
    def __init__(self, directory, token, monitor):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        path=Path(directory)
        info=path.lstat()
        if not path.is_absolute() or not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o077 or len(token)<32:
            raise ValueError('unsafe vault')
        self.cipher=AESGCM(hmac.digest(token.encode(),AAD,'sha256'))
        self.monitor=monitor
        self.db=sqlite3.connect(path/'watch.sqlite',check_same_thread=False,timeout=3)
        self.db.execute('CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, body BLOB NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, body BLOB NOT NULL)')
        self.book={}
        self.queue={}
        self.seen={}
        self.session={}
        self.memory={}
        self.nav=[]
        self.thresholds={}
        self.pending_archive=[]
        self.db.execute("CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY,body BLOB NOT NULL)")
        self.archived_stats={}
        for blob, in self.db.execute("SELECT body FROM decisions ORDER BY id"):
            record=self.open(blob)
            self.score(self.archived_stats,record['symbol'],record)
        self.outside={}
        self.previous=None
        row=self.db.execute('SELECT body FROM snapshots ORDER BY id DESC LIMIT 1').fetchone()
        if row:self.restore(self.open(row[0]))
        row=self.db.execute('SELECT body FROM revisions ORDER BY id DESC LIMIT 1').fetchone()
        if row:self.book=self.open(row[0])

    def open(self,blob):
        return json.loads(self.cipher.decrypt(blob[:12],blob[12:],AAD))

    def seal(self,raw):
        iv=os.urandom(12)
        return iv+self.cipher.encrypt(iv,raw,AAD)

    def restore(self,state):
        m=self.monitor
        m.set(state['rows'],0)
        m.stops=state['stops']
        m.pending=state['pending']
        m.ticks=state['ticks']
        m.sent={tuple(k):ts for k,ts in state['sent']}
        self.queue=state['queue']
        self.seen=state['seen']
        self.session=state['session']
        self.memory=state.get('memory',{})
        self.nav=state.get('nav',[])
        self.thresholds=state.get('thresholds',{})
        # Do not restore market evidence. Require a new verified quote before delivery.
        m.latest.clear()
    def configure_alert(self,data):
        import catalog,math
        symbol=data['symbol'].strip().upper()
        side=data['direction']
        key='user:'+symbol
        if side=='clear':
            self.thresholds.pop(symbol,None)
        else:
            catalog.active(symbol)
            level=data['level']
            if symbol not in self.monitor.rows or side not in ('above','below') or type(level) not in (float,int) or not math.isfinite(level) or not 0<level<=1e10:
                raise ValueError()
            self.thresholds[symbol]=dict(side=side,price=level)
        self.queue.pop(key,None)
        self.seen.pop(key,None)
        self.save()

    def evaluate_alert(self,symbol,now):
        rule=self.thresholds.get(symbol)
        item=self.monitor.latest.get(symbol,{})
        if not rule or not item.get('risk') or not item.get('timestamp',now+1)<=now<item.get('expires',0):return
        price=item['price']
        key='user:'+symbol
        above=rule['side']=='above'
        if not (price>=rule['price'] if above else price<=rule['price']):
            self.queue.pop(key,None)
            rule['sent']=False
            return
        if rule.get('sent'):return
        instant=datetime.fromtimestamp(item['timestamp']/1000,ZoneInfo('Europe/Istanbul'))
        label='üzerinde' if above else 'altında'
        self.enqueue(key,f"{symbol} {price} TL · {rule['price']} TL eşiğinde veya {label}. "
                      f"{instant:%H:%M:%S} TSİ · Fiyat değişebilir.",item['expires'],now,1,symbol,item['status'])

    def archive_value(self,now):
        # Only the latest fully verified intraday observation for each Istanbul date.
        import catalog
        rows=self.monitor.rows
        if not rows:return
        cash=next(iter(rows.values())).get('cash')
        if cash is None:return
        nav=cash
        sources=set()
        earliest=now
        for symbol,pos in rows.items():
            item=self.monitor.latest.get(symbol,{})
            if not (item.get('risk') and item.get('timestamp',now+1)<=now<item.get('expires',0)
                    and item.get('price',0)>0 and item.get('source') and pos.get('cash')==cash):return
            try:catalog.active(symbol)
            except ValueError:return
            sources.add(item['source'])
            earliest=min(earliest,item['timestamp'])
            nav+=item['price']*pos['lot']
        if len(sources)!=1 or now-earliest>3000:return
        day=datetime.fromtimestamp(now/1000,ZoneInfo('Europe/Istanbul')).date().isoformat()
        if self.nav and self.nav[-1]['day']==day:
            if now<=self.nav[-1]['time']+60000:return
            self.nav.pop()
        self.nav.append(dict(day=day,time=now,earliest=earliest,nav=round(nav,2),source=sources.pop()))
        self.nav=self.nav[-3650:]

    def nav_summary(self):
        if not self.nav:return ''
        sample=self.nav[-30:]
        values=[e['nav'] for e in sample]
        lo,hi=min(values),max(values)
        graph=''.join('▁▂▃▄▅▆▇█'[round(7*(v-lo)/(hi-lo)) if hi>lo else 3] for v in values)
        stamp=datetime.fromtimestamp(sample[-1]['time']/1000,ZoneInfo('Europe/Istanbul'))
        return f"\nSon ortak gözlem {stamp:%d.%m.%Y %H:%M} TSİ · {values[-1]:.2f} TL · {sample[-1]['source']}\n{graph} · nakit dahil, kapanış garantisi yok"

    def remember(self,symbol,now):
        item=self.monitor.latest.get(symbol,{})
        if not item.get('risk') or not item.get('timestamp',now+1)<=now<item.get('expires',0):return
        price=item.get('price')
        if not price or price<=0:return
        history=self.memory.setdefault(symbol,[])
        if history and history[-1]['time']>=item['timestamp']:return
        changed=not history or (history[-1]['state'],history[-1]['stop'])!=(item['status'],item['risk'].get('stop'))
        for row in history:
            age=item['timestamp']-row['time']
            for minutes in (15,60,1440):
                field="change_"+str(minutes)
                if field not in row and minutes*60000<=age<(minutes+1)*60000 and row["source"]==item["source"]:
                    row[field]=round(100*(price/row["price"]-1),3)
            if 'change' not in row and 300000<=age<=360000 and row['source']==item['source']:
                row['change']=round(100*(price/row['price']-1),3)
                row['observed']=item['timestamp']
        if changed:
            history.append(dict(time=item['timestamp'],state=item['status'],price=price,
                                reason=item.get('reason','')[:200],stop=item['risk'].get('stop'),source=item['source'],target=item['risk'].get('target'),scenarios=item.get('scenarios',[]),expires=item['expires']))
            if len(history)>1024:self.pending_archive.append(history.pop(0) | {"symbol":symbol})

    @staticmethod
    def score(stats,symbol,row):
        side={'İZLE':-1,'YENİDEN ALIM İZLE':1}.get(row['state'])
        if not side:return
        for minute in (5,15,60,1440):
            key='change' if minute==5 else 'change_'+str(minute)
            entry=stats.setdefault((symbol,minute),[0,0,0,''])
            entry[2]+=1
            if key not in row:continue
            value=side*row[key]
            entry[0]+=int(value>0)
            entry[1]+=1
            entry[3]=(entry[3]+('↑' if value>0 else '↓' if value<0 else '·'))[-24:]

    def performance(self):
        stats={key:list(value) for key,value in getattr(self,'archived_stats',{}).items()}
        for row in getattr(self,'pending_archive',[]):
            self.score(stats,row['symbol'],row)
        for symbol,rows in self.memory.items():
            for row in rows:self.score(stats,symbol,row)
        lines=[]
        for (symbol,minute),(hits,count,total,graph) in sorted(stats.items()):
            label='24 sa' if minute==1440 else f'{minute} dk'
            rate=f'{hits}/{count} · %{100*hits/count:.1f}' if count else 'ölçüm yok'
            lines.append(f'{symbol} {label} · {rate} · ölçülmeyen {total-count} {graph}')
        return ('\nYön uyumu · satış ve dönüş izlemleri, işlem getirisi değildir. Son 24 ölçüm.\n'+'\n'.join(lines[:120])
                + ('\nDiğer sonuçlar gösterilmiyor.' if len(lines)>120 else '')) if lines else ''

    def recall(self,question):
        codes=[s for s in self.memory if s in question.upper()]
        records=sorted(((r['time'],s,r) for s in codes or self.memory for r in self.memory[s]),reverse=True)
        lines=[]
        for ts,s,r in records[:5]:
            stamp=datetime.fromtimestamp(ts/1000,ZoneInfo('Europe/Istanbul')).strftime('%d.%m.%Y %H:%M')
            outcome=f"5–6 dk fiyat değişimi %{r['change']}" if 'change' in r else 'sonuç ölçülmedi'
            lines.append(f"{stamp} {s} {r['state']} {r['price']} TL · stop {r['stop']} · {r['reason']} · {outcome}")
        return 'Geçmiş öneriler · işlem veya kazanç kaydı değildir\n'+'\n'.join(lines) if lines else ''


    def save(self,book=None):
        m=self.monitor
        raw=json.dumps(dict(rows=m.rows,stops=m.stops,pending=m.pending,ticks=m.ticks,
                            sent=list(m.sent.items()),queue=self.queue,seen=self.seen,session=self.session,memory=self.memory,nav=self.nav,thresholds=self.thresholds),
                       allow_nan=False,separators=(',',':')).encode()
        if self.previous==raw and book is None and not self.pending_archive:return
        with self.db:
            for decision in self.pending_archive:
                self.db.execute("INSERT INTO decisions(body) VALUES(?)",(self.seal(json.dumps(decision,allow_nan=False).encode()),))
            self.db.execute('INSERT INTO snapshots(body) VALUES(?)',(self.seal(raw),))
            self.db.execute('DELETE FROM snapshots WHERE id < (SELECT MAX(id)-4 FROM snapshots)')
            if book is not None:
                self.db.execute('INSERT INTO revisions(body) VALUES(?)',(self.seal(json.dumps(book).encode()),))
                self.db.execute('DELETE FROM revisions WHERE id < (SELECT MAX(id)-9 FROM revisions)')
        for record in self.pending_archive:
            self.score(self.archived_stats,record['symbol'],record)
        self.pending_archive.clear()
        self.previous=raw
        if book is not None:self.book=book

    def sync(self,data,now):
        if data['op']=='read':return 200,self.book.copy() or {'revision':''}
        if data['op']!='store':raise ValueError()
        raw=base64.b64decode(data['data'],validate=True)
        if not 48<len(raw)<=160000 or not raw.startswith(b'BST1'):raise ValueError()
        rev=hashlib.sha256(raw).hexdigest()
        if rev==self.book.get('revision'):return 200,self.book.copy()
        if data['base']!=self.book.get('revision',''):return 409,{'error':'conflict'}
        watch=data['watch']
        ticks=watch['ticks']
        if type(ticks)!=int or not 3<=ticks<=6:raise ValueError()
        rows=cost_cycle.portfolio(watch) if watch['rows']!=[] else {}
        m=self.monitor
        prior=m.__dict__.copy()
        queue=self.queue.copy()
        outside=self.outside
        try:
            self.replace(rows,ticks,now)
            self.save(dict(data=data['data'],revision=rev))
        except Exception:
            m.__dict__.update(prior)
            self.queue=queue
            self.outside=outside
            raise
        return 200,self.book.copy()

    def replace(self,rows,ticks,now):
        self.monitor.set(rows,now)
        self.outside={}
        self.monitor.ticks=ticks
        self.queue={k:v for k,v in self.queue.items() if rows and not v.get('outside') and (not v.get('symbol') or v['symbol'] in rows)}

    def enqueue(self,key,text,expires,now,priority=1,symbol='',status=''):
        if expires<=now or self.seen.get(key,0)>now:return
        if key in self.queue:
            if symbol:
                job=self.queue[key]
                if (job['text'],job['status'])!=(text,status):
                    job.update(due=now,attempt=0,priority=priority)
                job.update(text=text,expires=expires,status=status,stamp=self.monitor.latest.get(symbol,{}).get('timestamp'))
            return
        if len(self.queue)>=256:
            for stale in [k for k,v in self.queue.items() if v['expires']<=now]:
                del self.queue[stale]
        if len(self.queue)>=256:
            worst=max(self.queue,key=lambda k:self.queue[k]['priority'])
            if self.queue[worst]['priority']<=priority:return
            del self.queue[worst]
        self.queue[key]=dict(text=text,expires=expires,due=now,attempt=0,priority=priority,symbol=symbol,status=status)
        if symbol and status not in ('STOP','TARGET','NEAR_STOP'):
            self.queue[key]['stamp']=self.monitor.latest.get(symbol,{}).get('timestamp')

    def general(self,key,text,expires,now):
        tag='general:'+str(key)
        cancel='Önceki fırsat iptal' in text
        if cancel:tag+=':cancel'
        self.enqueue(tag,text,expires,now,2)
        if tag in self.queue and isinstance(key,str):
            if cancel:self.queue[tag]['cancel']=key
            elif key in self.outside:
                self.queue[tag].update(outside=key,price=self.outside[key]['price'])
        self.save()

    def take(self,now):
        self.seen={k:v for k,v in self.seen.items() if v>now}
        for key in sorted(self.queue,key=lambda k:self.queue[k]['priority']):
            job=self.queue[key]
            if job['expires']<=now:
                del self.queue[key]
                continue
            if job['due']>now:continue
            if job.get('cancel') and not self.outside and not self.monitor.latest:continue
            if job.get('outside'):
                candidate=self.outside.get(job['outside'])
                if not candidate or candidate['expires_ms']<=now:continue
                if candidate['price']!=job['price']:
                    del self.queue[key]
                    continue
            if job.get('cancel') in self.outside:
                del self.queue[key]
                continue
            if job['symbol']:
                live=self.monitor.latest.get(job['symbol'])
                if not live or live.get('expires',0)<=now:continue
                if key.startswith('broker:') and not key.endswith(':'+str(live.get('broker_context',{}).get('ts'))):
                    del self.queue[key]
                    continue
                if live['status']!=job['status'] or (job.get('stamp') and job['stamp']!=live.get('timestamp')):
                    del self.queue[key]
                    continue
            job['due']=now+30000
            self.save()
            return key,job['text']
        self.save()

    def ack(self,key,success,now,delivery=None):
        job=self.queue.get(key)
        if not job or (delivery is not None and delivery!=job):return
        if success:
            if key.startswith("user:") and key[5:] in self.thresholds:self.thresholds[key[5:]]["sent"]=True
            self.seen[key]=max(job['expires'],now+600000)
            del self.queue[key]
        else:
            job['attempt']+=1
            job['due']=now+min(60000,500*2**min(7,job['attempt']-1))
        self.save()

    def phase(self,state,now,publish):
        stamp=datetime.fromtimestamp(now/1000,ZoneInfo('Europe/Istanbul'))
        today=stamp.date().isoformat()
        connected=state['connection']
        session=state['session']
        prior=self.session.get('connection')
        m=self.monitor
        lines=[]
        if prior!=connected and prior is not None:
            lines.append('Bağlantı '+('yeniden kuruldu' if connected=='CONNECTED' else 'doğrulanamadı')+' · Seans '+session)
        self.session['connection']=connected
        if self.session.get('day')!=today:
            self.session.update(day=today,highs=0,stops=0)
        if session=='OPEN':
            self.session['highs']=max(self.session['highs'],len(self.outside))
            self.session['stops']=max(self.session['stops'],sum(x.get('state')=='STOP' for x in m.stops.values()))
        if connected=='CONNECTED' and session=='OPEN':
            self.session['opened']=today
        if connected=='CONNECTED' and session=='CLOSED':
            phase='after' if self.session.get('opened')==today else 'prep'
            if self.session.get(phase)!=today:
                self.session[phase]=today
                lines.append(('Seans sonrası' if phase=='after' else 'Kapalı seans hazırlığı')+
                             f" · {len(m.rows)} hisse, {len(m.stops)} stop, {len(m.pending)} koşullu dönüş. Gün içi en çok {self.session['highs']} eşzamanlı fırsat, {self.session['stops']} stop ihlali. Canlı öneri beklemede.")
        if lines:self.session['summary']=' '.join(lines)
        if publish and m.rows:
            for line in lines:
                self.enqueue(today+line,line+' '+stamp.strftime('%H:%M TSİ'),now+300000,now,2)
        self.save()


def worker(stop,store,lock,send,state):
    while not stop.wait(.4):
        try:
            with lock:
                now=time.time_ns()//1000000
                store.archive_value(now)
                store.phase(state(now),now,send is not None)
                task=store.take(now) if send else None
                if task:delivery=store.queue[task[0]].copy()
            if not task:continue
            key,text=task
            try:
                send(text)
                success=True
            except Exception:
                success=False
            with lock:store.ack(key,success,time.time_ns()//1000000,delivery)
        except Exception:
            print('İzleme deposu kontrol edilemedi',flush=True)
            stop.wait(5)
